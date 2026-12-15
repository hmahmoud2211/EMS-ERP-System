"""Standing delegations over HTTP (D-089): one's own, or anyone's with the manage permission."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.models import GENERIC_REQUEST
from app.modules.approvals.tests.requests import form_version, request_type
from app.modules.approvals.tests.support import (
    Person,
    Staff,
    caller,
    published_workflow,
    user_step,
)
from tests.support.access import GrantTable
from tests.support.api import error_code, field_errors

DELEGATIONS = "/api/v1/approval-delegations"


def _window(days: int = 7) -> dict[str, str]:
    now = datetime.now(UTC)
    return {"starts_at": now.isoformat(), "ends_at": (now + timedelta(days=days)).isoformat()}


def _body(delegate: Person, **extra: str) -> dict[str, str]:
    return {"delegate_user_id": str(delegate.user_id), **_window(), **extra}


async def test_a_user_delegates_their_own_tasks_and_revokes_it(
    client: httpx.AsyncClient, grants: GrantTable, staff: Staff, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    me, delegate, other = [await staff.person() for _ in range(3)]
    headers = caller(grants, org, me).headers
    response = await client.post(DELEGATIONS, headers=headers, json=_body(delegate))
    assert response.status_code == 201, response.text
    created = response.json()
    assert (created["delegator"]["id"], created["created_by_id"]) == (str(me.user_id),) * 2
    # Someone else's delegation is theirs alone.
    other_headers = caller(grants, org, other).headers
    assert (await client.get(DELEGATIONS, headers=other_headers)).json()["items"] == []
    revoke = f"{DELEGATIONS}/{created['id']}/actions/revoke"
    assert error_code(await client.post(revoke, headers=other_headers)) == (404, "not_found")
    # The delegate sees it, but only the delegator ends it.
    delegate_headers = caller(grants, org, delegate).headers
    (seen,) = (await client.get(DELEGATIONS, headers=delegate_headers)).json()["items"]
    assert seen["id"] == created["id"]
    assert seen["request_type"] is None
    names = {
        person["id"]: person["display_name"] for person in (seen["delegator"], seen["delegate"])
    }
    assert set(names) == {str(me.user_id), str(delegate.user_id)}
    assert all(names.values())
    assert error_code(await client.post(revoke, headers=delegate_headers)) == (404, "not_found")
    revoked = await client.post(revoke, headers=headers)
    assert revoked.status_code == 200, revoked.text
    assert revoked.json()["revoked_at"] is not None
    assert error_code(await client.post(revoke, headers=headers)) == (
        409,
        "invalid_state_transition",
    )


async def test_a_delegation_needs_two_members_and_a_future_end(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    me, colleague = await staff.person(), await staff.person()
    outsider = await factories.users.create(db_session)
    outsider_id = str(outsider.id)
    await db_session.commit()
    headers = caller(grants, org, me).headers
    cases = [
        ({"delegate_user_id": outsider_id}, {("delegate_user_id", "invalid_reference")}),
        ({"delegate_user_id": str(me.user_id)}, {("delegate_user_id", "invalid_reference")}),
        (
            {"ends_at": (datetime.now(UTC) - timedelta(hours=1)).isoformat()},
            {("ends_at", "out_of_range")},
        ),
    ]
    for change, expected in cases:
        response = await client.post(DELEGATIONS, headers=headers, json=_body(colleague) | change)
        assert error_code(response) == (422, "validation_error")
        assert field_errors(response) == expected


async def test_a_manager_of_delegations_covers_anyones(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    hr, away, delegate, plain = [await staff.person() for _ in range(4)]
    await db_session.commit()  # The refused request rolls back what wasn't committed.
    on_behalf = _body(delegate, delegator_user_id=str(away.user_id))
    plain_headers = caller(grants, org, plain).headers
    refused = await client.post(DELEGATIONS, headers=plain_headers, json=on_behalf)
    assert error_code(refused) == (403, "permission_denied")
    hr_headers = caller(
        grants, org, hr, permissions.TASKS_ACT, permissions.DELEGATIONS_MANAGE
    ).headers
    response = await client.post(DELEGATIONS, headers=hr_headers, json=on_behalf)
    assert response.status_code == 201, response.text
    assert response.json()["delegator"]["id"] == str(away.user_id)
    assert response.json()["created_by_id"] == str(hr.user_id)
    (listed,) = (await client.get(DELEGATIONS, headers=hr_headers)).json()["items"]
    revoke = f"{DELEGATIONS}/{listed['id']}/actions/revoke"
    assert (await client.post(revoke, headers=hr_headers)).status_code == 200


async def test_a_delegation_may_cover_one_request_type_of_the_organization(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    """Which tasks it then covers is the acceptance scenario's (`test_request_routing.py`)."""
    org = org_a.organization_id
    me, colleague = await staff.person(), await staff.person()
    kinds = []
    for organization_id in (org, org_b.organization_id):
        workflow_id = await published_workflow(
            db_session, organization_id, [user_step(1, me)], entity_type=GENERIC_REQUEST
        )
        form = await form_version(db_session, organization_id)
        kind = await request_type(db_session, organization_id, workflow_id, form.form_definition_id)
        kinds.append(str(kind.id))
    await db_session.commit()
    headers = caller(grants, org, me).headers
    for unknown in (kinds[1], str(uuid.uuid7())):
        body = _body(colleague, request_type_id=unknown)
        response = await client.post(DELEGATIONS, headers=headers, json=body)
        assert field_errors(response) == {("request_type_id", "invalid_reference")}
    body = _body(colleague, request_type_id=kinds[0])
    response = await client.post(DELEGATIONS, headers=headers, json=body)
    assert response.status_code == 201, response.text
    assert response.json()["request_type"]["id"] == kinds[0]
    (listed,) = (await client.get(DELEGATIONS, headers=headers)).json()["items"]
    assert listed["request_type"]["name_en"] == "Synthetic request type"
