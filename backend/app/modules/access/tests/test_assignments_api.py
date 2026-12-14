"""Role assignments: granting and revoking roles, and the SoD-06 rules (PERMISSIONS §1, §8)."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.conftest import make_super_admin
from app.modules.access.tests.endpoints import ASSIGNMENTS, new_assignment
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign, template_id
from app.modules.organizations.interface import Branch, Department
from app.modules.users.interface import UserType
from app.shared.services.scope import DataScope
from tests.support.access import STALE_AUTHENTICATION, Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of


async def create(
    client: httpx.AsyncClient, caller: Caller, records: AccessRecords, **body: Any
) -> httpx.Response:
    """Assigns `records`' unassigned role to their account, with `body` on top."""
    payload = new_assignment(records) | {k: str(v) if v else v for k, v in body.items()}
    return await client.post(ASSIGNMENTS, headers=caller.headers, json=payload)


async def test_grants_a_role_and_records_who_granted_it(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    response = await create(
        client,
        admin,
        org_a,
        scope_type="department",
        scope_id=org_a.department_id,
        valid_from="2027-01-01",
        valid_until="2027-12-31",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert response.headers["Location"].endswith(f"{ASSIGNMENTS}/{body['id']}")
    assert body["role"]["id"] == str(org_a.role_id)
    expected = {
        "user_id": str(org_a.user_id),
        "organization_id": str(org_a.organization_id),
        "scope_type": "department",
        "scope_id": str(org_a.department_id),
        "valid_from": "2027-01-01",
        "valid_until": "2027-12-31",
        "revoked_at": None,
        "revoked_by_id": None,
        "created_by_id": str(admin.user_id),
    }
    assert {name: body[name] for name in expected} == expected
    assert await security_events_of(db_session, org_a.user_id) == ["role_assigned"]


async def test_nobody_grants_a_role_to_themselves(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    """SoD-06 holds for super admins too."""
    await make_super_admin(db_session, admin)
    response = await create(client, admin, org_a, user_id=admin.user_id)
    assert error_code(response) == (403, "access.self_grant")


@pytest.mark.parametrize("template", ["super_admin", "it_admin", "auditor"])
async def test_platform_administration_roles_need_a_super_admin(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    group_admin: Caller,
    org_a: AccessRecords,
    template: str,
) -> None:
    role_id = await template_id(db_session, template)
    refused = await create(client, group_admin, org_a, role_id=role_id)
    assert error_code(refused) == (403, "access.super_admin_required")

    await make_super_admin(db_session, group_admin)
    granted = await create(client, group_admin, org_a, role_id=role_id)
    assert granted.status_code == 201, granted.text


async def test_a_custom_role_that_administers_access_needs_a_super_admin(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    admin: Caller,
    org_a: AccessRecords,
) -> None:
    """A copy of an administration role can't dodge the rule."""
    role = await factories.roles.custom(
        db_session, org_a.organization_id, {"access.assignments.manage": DataScope.ORGANIZATION}
    )
    role_id = role.id
    await db_session.commit()
    response = await create(client, admin, org_a, role_id=role_id)
    assert error_code(response) == (403, "access.super_admin_required")


async def test_a_role_reaching_every_organization_needs_a_group_wide_grant(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    group_admin: Caller,
    org_a: AccessRecords,
) -> None:
    role_id = await template_id(db_session, "ceo")
    refused = await create(client, admin, org_a, role_id=role_id)
    assert error_code(refused) == (403, "access.group_scope_required")
    granted = await create(client, group_admin, org_a, role_id=role_id)
    assert granted.status_code == 201, granted.text


@pytest.mark.parametrize(
    ("user_type", "template"),
    [(UserType.EXTERNAL_CUSTOMER, "employee"), (UserType.INTERNAL, "external_supplier")],
)
async def test_the_account_type_must_be_the_roles(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    admin: Caller,
    org_a: AccessRecords,
    user_type: UserType,
    template: str,
) -> None:
    user = await factories.users.create(db_session, user_type=user_type)
    user_id = user.id
    role_id = await template_id(db_session, template)
    await db_session.commit()
    response = await create(client, admin, org_a, user_id=user_id, role_id=role_id)
    assert error_code(response) == (422, "access.user_type_mismatch")


async def test_project_scopes_wait_for_the_projects_module(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords
) -> None:
    response = await create(client, admin, org_a, scope_type="project", scope_id=uuid.uuid7())
    assert error_code(response) == (422, "access.scope_not_supported")


SHAPES: dict[str, tuple[dict[str, Any], tuple[str, str]]] = {
    "organization_with_place": ({"scope_id": uuid.uuid7()}, ("scope_id", "invalid_reference")),
    "branch_without_place": ({"scope_type": "branch"}, ("scope_id", "required")),
    "unknown_branch": (
        {"scope_type": "branch", "scope_id": uuid.uuid7()},
        ("scope_id", "invalid_reference"),
    ),
    "dates_reversed": (
        {"valid_from": "2027-02-01", "valid_until": "2027-01-31"},
        ("valid_until", "out_of_range"),
    ),
    "unknown_role": ({"role_id": uuid.uuid7()}, ("role_id", "invalid_reference")),
    "unknown_user": ({"user_id": uuid.uuid7()}, ("user_id", "invalid_reference")),
}


@pytest.mark.parametrize("case", SHAPES)
async def test_refuses_an_invalid_assignment(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, case: str
) -> None:
    body, problem = SHAPES[case]
    response = await create(client, admin, org_a, **body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {problem}


@pytest.mark.parametrize(("scope_type", "model"), [("branch", Branch), ("department", Department)])
async def test_an_inactive_place_cannot_be_assigned(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    org_a: AccessRecords,
    scope_type: str,
    model: type[Branch] | type[Department],
) -> None:
    place_id = org_a.id_of(scope_type)
    await db_session.execute(update(model).where(model.id == place_id).values(status="inactive"))
    await db_session.commit()
    response = await create(client, admin, org_a, scope_type=scope_type, scope_id=place_id)
    assert field_errors(response) == {("scope_id", "inactive_reference")}


async def test_a_live_assignment_is_unique_until_revoked(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords
) -> None:
    first = await create(client, admin, org_a)
    assert first.status_code == 201
    again = await create(client, admin, org_a)
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("role_id", "not_unique")}
    elsewhere = await create(client, admin, org_a, scope_type="branch", scope_id=org_a.branch_id)
    assert elsewhere.status_code == 201

    revoke = f"{ASSIGNMENTS}/{first.json()['id']}/actions/revoke"
    assert (await client.post(revoke, headers=admin.headers)).status_code == 200
    assert (await create(client, admin, org_a)).status_code == 201


async def test_revoking_ends_the_assignment_and_keeps_the_record(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    revoke = f"{ASSIGNMENTS}/{org_a.assignment_id}/actions/revoke"
    response = await client.post(revoke, headers=admin.headers)
    assert response.status_code == 200
    assert response.json()["revoked_at"] is not None
    assert response.json()["revoked_by_id"] == str(admin.user_id)

    again = await client.post(revoke, headers=admin.headers)
    assert error_code(again) == (409, "invalid_state_transition")
    listed = await client.get(ASSIGNMENTS, headers=admin.headers)
    assert [item["id"] for item in listed.json()["items"]] == [str(org_a.assignment_id)]
    assert await security_events_of(db_session, org_a.user_id) == ["role_revoked"]


async def test_revoking_an_administration_role_needs_a_super_admin(
    client: httpx.AsyncClient, db_session: AsyncSession, group_admin: Caller, org_a: AccessRecords
) -> None:
    role_id = await template_id(db_session, "it_admin")
    assignment_id = await assign(db_session, org_a.user_id, role_id, org_a.organization_id)
    await db_session.commit()
    revoke = f"{ASSIGNMENTS}/{assignment_id}/actions/revoke"
    response = await client.post(revoke, headers=group_admin.headers)
    assert error_code(response) == (403, "access.super_admin_required")


async def test_changes_need_a_recent_sign_in(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords
) -> None:
    """Step-up (SECURITY §3.7): an hour-old sign-in can read but not grant or revoke."""
    stale = admin.headers | STALE_AUTHENTICATION
    granted = await client.post(ASSIGNMENTS, headers=stale, json=new_assignment(org_a))
    assert error_code(granted) == (403, "reauthentication_required")
    revoke = f"{ASSIGNMENTS}/{org_a.assignment_id}/actions/revoke"
    assert error_code(await client.post(revoke, headers=stale)) == (
        403,
        "reauthentication_required",
    )
    assert (await client.get(ASSIGNMENTS, headers=stale)).status_code == 200
