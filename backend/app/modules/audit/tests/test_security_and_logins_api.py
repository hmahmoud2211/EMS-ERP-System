"""Security events and the login history (SECURITY §3.2, §14).

An organization-wide reader sees the organization's own security events and those about its
members' accounts, and its members' sign-ins. Attempts that matched no account need `all`.
"""

import uuid

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.tests.endpoints import LOGIN_EVENTS, SECURITY_EVENTS
from app.modules.audit.tests.factories import AuditRecords
from app.modules.auth.interface import LoginEvent, LoginEventType
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from tests.support.access import Caller


async def _ids(client: httpx.AsyncClient, url: str, caller: Caller) -> set[str]:
    response = await client.get(url, headers=caller.headers, params={"limit": 100})
    assert response.status_code == 200, response.text
    return {item["id"] for item in response.json()["items"]}


async def test_security_events_of_the_organization_and_its_members(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    group_auditor: Caller,
    org_a: AuditRecords,
    org_b: AuditRecords,
) -> None:
    record_security_event(
        db_session,
        SecurityEventType.ROLE_ASSIGNED,
        user_id=uuid.uuid7(),
        organization_id=org_a.organization_id,
    )
    await db_session.commit()

    events = (
        await client.get(SECURITY_EVENTS, headers=admin.headers, params={"limit": 100})
    ).json()["items"]
    assert {(event["event_type"], event["organization_id"]) for event in events} == {
        ("account_locked", None),
        ("role_assigned", str(org_a.organization_id)),
    }
    assert str(org_b.security_event_id) in await _ids(client, SECURITY_EVENTS, group_auditor)


async def test_the_login_history_of_the_organizations_members(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    group_auditor: Caller,
    org_a: AuditRecords,
    org_b: AuditRecords,
) -> None:
    unknown_id = uuid.uuid7()
    unknown = LoginEvent(
        id=unknown_id,
        identifier_masked="s***@example.test",
        event_type=LoginEventType.LOGIN_FAILURE,
        failure_reason="unknown_identifier",
    )
    db_session.add(unknown)
    await db_session.commit()

    assert await _ids(client, LOGIN_EVENTS, admin) == {str(org_a.login_event_id)}
    everything = await _ids(client, LOGIN_EVENTS, group_auditor)
    assert {str(org_b.login_event_id), str(unknown_id)} <= everything
    detail = await client.get(f"{LOGIN_EVENTS}/{unknown_id}", headers=group_auditor.headers)
    assert detail.json()["identifier_masked"] == "s***@example.test"
