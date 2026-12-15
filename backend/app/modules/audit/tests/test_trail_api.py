"""The audit trail viewer and chain verification (SECURITY §13, D-073).

An organization-wide reader sees the organization's events and the account events of its members;
a group-wide reader sees everything. Verifying recomputes the chains it may see.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import assign
from app.modules.audit import permissions
from app.modules.audit.services import verification
from app.modules.audit.tests.endpoints import SECURITY_EVENTS, TRAIL, VERIFY
from app.modules.audit.tests.factories import AuditRecords
from app.modules.users.tests.factories import UserFactory, passwords_for
from app.shared.models.audit import ACCOUNT_ENTITY
from app.shared.models.audited import REDACTED
from app.shared.services.audit.chain import ChainCheck
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with


async def _all_items(client: httpx.AsyncClient, caller: Caller, **params: Any) -> list[Any]:
    """Every page of the trail."""
    items: list[Any] = []
    query: dict[str, Any] = {"limit": 100, **params}
    while True:
        page = (await client.get(TRAIL, headers=caller.headers, params=query)).json()
        items += page["items"]
        if not page["page"]["has_more"]:
            return items
        query["cursor"] = page["page"]["next_cursor"]


async def test_shows_the_organizations_events_and_its_members_account_events(
    client: httpx.AsyncClient, admin: Caller, org_a: AuditRecords, org_b: AuditRecords
) -> None:
    items = await _all_items(client, admin)
    organizations = {item["organization_id"] for item in items}
    assert organizations == {str(org_a.organization_id), None}
    deployment = {item["entity_id"] for item in items if item["organization_id"] is None}
    assert deployment == {str(org_a.user_id)}
    actions = {item["action"] for item in items if item["organization_id"] is None}
    assert actions == {"users.user.created", "security.account_locked"}
    assert str(org_b.user_id) not in {item["entity_id"] for item in items}


async def test_a_group_wide_reader_sees_every_organization_and_the_deployment(
    client: httpx.AsyncClient, group_auditor: Caller, org_a: AuditRecords, org_b: AuditRecords
) -> None:
    for organization in (org_b.organization_id, None):
        params = (
            {"organization_id": str(organization)}
            if organization
            else {"organization_id__isnull": "true", "entity_id": str(org_b.user_id)}
        )
        items = await _all_items(client, group_auditor, **params)
        assert items, organization


async def test_the_detail_shows_what_changed_with_secrets_redacted(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: AuditRecords,
    db_session: AsyncSession,
    settings: Settings,
) -> None:
    user = await UserFactory().with_password(db_session, passwords_for(settings))
    user_id = user.id
    await assign(db_session, user_id, org_a.role_id, org_a.organization_id)
    await db_session.commit()

    params = {"entity_id": str(user_id), "action": "users.user.created"}
    (item,) = await _all_items(client, admin, **params)
    response = await client.get(f"{TRAIL}/{item['id']}", headers=admin.headers)
    assert response.status_code == 200
    event = response.json()
    assert event["entity_type"] == ACCOUNT_ENTITY
    assert event["changes"]["after"]["email"].endswith("@example.test")
    assert event["changes"]["after"]["password_hash"] == REDACTED
    assert len(event["hash"]) == len(event["prev_hash"]) == 64
    assert event["chain_id"] == "00000000-0000-0000-0000-000000000000"


async def test_a_change_through_the_api_names_its_actor_and_request(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AuditRecords
) -> None:
    caller = caller_with(
        grants, org_a.organization_id, permissions.VIEW, "organizations.branches.manage"
    )
    branch = f"/api/v1/branches/{org_a.branch_id}"
    renamed = await client.patch(
        branch, headers=caller.headers, json={"version": 1, "name_en": "Synthetic Renamed"}
    )
    assert renamed.status_code == 200, renamed.text

    params = {"entity_id": str(org_a.branch_id), "action": "organizations.branch.updated"}
    (item,) = await _all_items(client, caller, **params)
    event = (await client.get(f"{TRAIL}/{item['id']}", headers=caller.headers)).json()
    assert (event["actor_user_id"], event["actor_type"]) == (str(caller.user_id), "user")
    assert event["request_id"] == renamed.headers["X-Request-ID"]
    assert event["ip_address"] is not None
    assert event["changes"]["after"] == {"name_en": "Synthetic Renamed"}


async def test_verifies_the_organizations_chain(
    client: httpx.AsyncClient, admin: Caller, org_a: AuditRecords
) -> None:
    response = await client.post(VERIFY, headers=admin.headers)
    assert response.status_code == 200
    (chain,) = response.json()["chains"]
    assert response.json()["intact"] is True
    assert chain["chain_id"] == chain["organization_id"] == str(org_a.organization_id)
    assert (chain["intact"], chain["broken_at"]) == (True, None)
    assert chain["events"] > 0


async def test_a_group_wide_reader_verifies_every_chain(
    client: httpx.AsyncClient, group_auditor: Caller, org_a: AuditRecords, org_b: AuditRecords
) -> None:
    response = await client.post(VERIFY, headers=group_auditor.headers)
    organizations = {chain["organization_id"] for chain in response.json()["chains"]}
    assert {str(org_a.organization_id), str(org_b.organization_id), None} <= organizations
    assert response.json()["intact"] is True


async def test_a_broken_chain_is_a_critical_security_event(
    client: httpx.AsyncClient,
    grants: GrantTable,
    admin: Caller,
    org_a: AuditRecords,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Detection itself is tested on tampered data in `tests/shared/audit/test_chain.py`."""

    async def broken(_: AsyncSession, chain_id: uuid.UUID) -> ChainCheck:
        return ChainCheck(chain_id, 2, 3)

    monkeypatch.setattr(verification, "verify_chain", broken)
    response = await client.post(VERIFY, headers=admin.headers)
    assert response.json()["intact"] is False
    assert response.json()["chains"][0]["broken_at"] == 3

    reader = caller_with(
        grants, org_a.organization_id, permissions.SECURITY_EVENTS_VIEW, scope=DataScope.ALL
    )
    params = {"event_type": "hash_chain_break"}
    (event,) = (await client.get(SECURITY_EVENTS, headers=reader.headers, params=params)).json()[
        "items"
    ]
    assert (event["severity"], event["organization_id"]) == ("critical", str(org_a.organization_id))
    assert event["details"] == {"chain_id": str(org_a.organization_id), "broken_at": 3}
