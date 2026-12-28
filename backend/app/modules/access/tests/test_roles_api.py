"""Roles: the seeded group-wide roles and each organization's custom roles (PERMISSIONS §5)."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import build_registry
from app.modules.access.enums import EMPLOYEE, SUPER_ADMIN
from app.modules.access.services.sync import sync_permissions
from app.modules.access.tests.conftest import ALL_PERMISSIONS, make_super_admin
from app.modules.access.tests.endpoints import ASSIGNMENTS, ROLES
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign, template_id
from app.modules.access.tests.test_templates import EXPECTED
from app.shared.models.audit import AuditEvent
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with, ensure_test_user
from tests.support.api import error_code, field_errors
from tests.support.audit import security_details


def grant(permission: str, scope: str = "organization") -> dict[str, str]:
    return {"permission": permission, "data_scope": scope}


async def patch(
    client: httpx.AsyncClient, caller: Caller, role_id: uuid.UUID, **changes: Any
) -> httpx.Response:
    """PATCH at the role's current version."""
    current = await client.get(f"{ROLES}/{role_id}", headers=caller.headers)
    assert current.status_code == 200, current.text
    body = changes | {"version": current.json()["version"]}
    return await client.patch(f"{ROLES}/{role_id}", headers=caller.headers, json=body)


async def _role_changes(session: AsyncSession) -> list[tuple[str, str]]:
    return [(d["role_id"], d["change"]) for d in await security_details(session, "role_changed")]


async def test_lists_the_group_wide_roles_and_the_organizations_own(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords
) -> None:
    response = await client.get(ROLES, headers=admin.headers, params={"limit": 100})
    items = response.json()["items"]
    group = {item["code"]: item for item in items if item["organization_id"] is None}
    assert set(group) == {*EXPECTED, SUPER_ADMIN}
    assert group[SUPER_ADMIN]["is_system"] is True
    own = {item["id"] for item in items if item["organization_id"] is not None}
    assert str(org_a.role_id) in own
    assert len(own) == 2


async def test_reads_a_role_with_its_grants_in_code_order(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller
) -> None:
    role_id = await template_id(db_session, EMPLOYEE)
    response = await client.get(f"{ROLES}/{role_id}", headers=admin.headers)
    assert response.status_code == 200
    assert response.json()["permissions"] == [
        grant("approvals.requests.create"),
        grant("approvals.tasks.act"),
        grant("calendar.view"),
        grant("communication.announcements.view"),
        grant("documents.view"),
        grant("employees.directory.view"),
        grant("organizations.view"),
        grant("projects.view", "project"),
    ]


async def test_creates_a_custom_role_of_the_active_organization(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    body = {
        "code": " synthetic_lead ",
        "name_ar": "قائد تجريبي",
        "requires_mfa": True,
        "permissions": [grant("users.view", "department"), grant("employees.view", "team")],
    }
    response = await client.post(ROLES, headers=admin.headers, json=body)
    assert response.status_code == 201, response.text
    role = response.json()
    assert response.headers["Location"].endswith(f"{ROLES}/{role['id']}")
    expected = {
        "code": "synthetic_lead",
        "organization_id": str(org_a.organization_id),
        "template_code": None,
        "is_system": False,
        "requires_mfa": True,
        "user_type": "internal",
        "version": 1,
        "permissions": [grant("employees.view", "team"), grant("users.view", "department")],
    }
    assert {name: role[name] for name in expected} == expected
    assert await _role_changes(db_session) == [(role["id"], "created")]


async def test_codes_are_lower_case_identifiers(client: httpx.AsyncClient, admin: Caller) -> None:
    for code in ("Synthetic_Lead", "9lives", "synthetic lead", "x"):
        body = {"code": code, "name_en": "Synthetic"}
        response = await client.post(ROLES, headers=admin.headers, json=body)
        assert field_errors(response) == {("code", "invalid_format")}, code


async def test_codes_are_unique_within_an_organization(
    client: httpx.AsyncClient, grants: GrantTable, admin: Caller, org_b: AccessRecords
) -> None:
    body = {"code": "synthetic_twin", "name_en": "Synthetic Twin"}
    assert (await client.post(ROLES, headers=admin.headers, json=body)).status_code == 201
    again = await client.post(ROLES, headers=admin.headers, json=body)
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("code", "not_unique")}
    admin_b = caller_with(grants, org_b.organization_id, *ALL_PERMISSIONS)
    assert (await client.post(ROLES, headers=admin_b.headers, json=body)).status_code == 201


async def test_refuses_unknown_repeated_and_group_wide_grants(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    """Only group-wide roles reach every organization, so a custom role can't grant `all`."""
    body = {
        "code": "synthetic_bad",
        "name_en": "Synthetic Bad",
        "permissions": [
            grant("synthetic.unknown"),
            grant("users.view"),
            grant("users.view", "team"),
            grant("employees.view", "all"),
        ],
    }
    response = await client.post(ROLES, headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {
        ("permissions.0.permission", "invalid_reference"),
        ("permissions.2.permission", "not_unique"),
        ("permissions.3.data_scope", "invalid_choice"),
    }


async def test_a_deprecated_permission_cannot_be_granted(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller
) -> None:
    definitions = dict(build_registry().permissions)
    del definitions["employees.delete"]
    await sync_permissions(db_session, definitions)
    body = {"code": "synthetic_old", "name_en": "Old", "permissions": [grant("employees.delete")]}
    response = await client.post(ROLES, headers=admin.headers, json=body)
    assert field_errors(response) == {("permissions.0.permission", "invalid_reference")}


async def test_a_role_needs_a_name(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.post(ROLES, headers=admin.headers, json={"code": "synthetic_nameless"})
    assert field_errors(response) == {("name_en", "required"), ("name_ar", "required")}


async def test_updates_names_mfa_and_grants_with_optimistic_locking(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    renamed = await patch(client, admin, org_a.role_id, name_ar="دور معدل", requires_mfa=True)
    assert (renamed.json()["version"], renamed.json()["requires_mfa"]) == (2, True)

    regranted = await patch(
        client, admin, org_a.role_id, permissions=[grant("employees.view", "department")]
    )
    assert regranted.status_code == 200, regranted.text
    assert regranted.json()["version"] == 3
    assert regranted.json()["permissions"] == [grant("employees.view", "department")]

    stale = {"version": 2, "name_en": "Synthetic Stale"}
    response = await client.patch(f"{ROLES}/{org_a.role_id}", headers=admin.headers, json=stale)
    assert error_code(response) == (409, "version_conflict")
    role_id = str(org_a.role_id)
    assert await _role_changes(db_session) == [(role_id, "updated"), (role_id, "updated")]
    # The grants are in the trail too, in the role's organization's chain.
    statement = select(AuditEvent.action, AuditEvent.chain_id).where(
        AuditEvent.entity_id == org_a.role_id, AuditEvent.entity_type == "access.role_permission"
    )
    grants = {(action, chain) for action, chain in await db_session.execute(statement)}
    assert {action for action, _ in grants} == {
        "access.role_permission.created",
        "access.role_permission.deleted",
    }
    assert {chain for _, chain in grants} == {org_a.organization_id}


async def test_templates_change_only_with_a_group_wide_grant(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, group_admin: Caller
) -> None:
    role_id = await template_id(db_session, "sales_engineer")
    refused = await patch(client, admin, role_id, name_en="Synthetic Sales")
    assert error_code(refused) == (403, "access.group_scope_required")

    widened = await patch(client, group_admin, role_id, permissions=[grant("users.view", "all")])
    assert widened.status_code == 200, widened.text
    assert widened.json()["permissions"] == [grant("users.view", "all")]


async def test_the_system_role_never_changes(
    client: httpx.AsyncClient, db_session: AsyncSession, group_admin: Caller
) -> None:
    role_id = await template_id(db_session, SUPER_ADMIN)
    response = await patch(client, group_admin, role_id, name_en="Synthetic Root")
    assert error_code(response) == (409, "access.system_role")
    deleted = await client.delete(f"{ROLES}/{role_id}", headers=group_admin.headers)
    assert error_code(deleted) == (409, "access.system_role")


async def test_templates_are_never_deleted(
    client: httpx.AsyncClient, db_session: AsyncSession, group_admin: Caller
) -> None:
    role_id = await template_id(db_session, "sales_engineer")
    response = await client.delete(f"{ROLES}/{role_id}", headers=group_admin.headers)
    assert error_code(response) == (409, "access.template_role")


async def test_only_a_role_never_assigned_can_be_deleted(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: AccessRecords
) -> None:
    """Assignments, revoked ones too, are the history of who held the role."""
    assignment_url = f"{ASSIGNMENTS}/{org_a.assignment_id}"
    held = (await client.get(assignment_url, headers=admin.headers)).json()["role"]["id"]
    revoked = await client.post(f"{assignment_url}/actions/revoke", headers=admin.headers)
    assert revoked.status_code == 200
    response = await client.delete(f"{ROLES}/{held}", headers=admin.headers)
    assert error_code(response) == (409, "record_in_use")

    unused = await client.delete(f"{ROLES}/{org_a.role_id}", headers=admin.headers)
    assert unused.status_code == 204
    gone = await client.get(f"{ROLES}/{org_a.role_id}", headers=admin.headers)
    assert error_code(gone) == (404, "not_found")
    assert await _role_changes(db_session) == [(str(org_a.role_id), "deleted")]


@pytest.fixture
async def held_role(
    db_session: AsyncSession, factories: AccessFactories, admin: Caller, org_a: AccessRecords
) -> uuid.UUID:
    """A custom role granting `users.view` at department scope, assigned to `admin`."""
    role = await factories.roles.custom(
        db_session, org_a.organization_id, {"users.view": DataScope.DEPARTMENT}
    )
    await ensure_test_user(db_session, admin.user_id)
    await assign(db_session, admin.user_id, role.id, org_a.organization_id)
    await db_session.commit()
    return role.id


@pytest.mark.parametrize(
    "permissions",
    [
        [grant("users.view")],
        [grant("users.view", "department"), grant("employees.view", "own")],
    ],
    ids=["wider", "added"],
)
async def test_nobody_widens_a_role_they_hold(
    client: httpx.AsyncClient, admin: Caller, held_role: uuid.UUID, permissions: list[Any]
) -> None:
    """SoD-06: the change would add to the caller's own access."""
    response = await patch(client, admin, held_role, permissions=permissions)
    assert error_code(response) == (403, "access.self_grant")


@pytest.mark.parametrize(
    "changes",
    [
        {"permissions": [grant("users.view", "own")]},
        {"permissions": [grant("users.view", "department")]},
        {"permissions": []},
        {"name_en": "Synthetic Renamed"},
    ],
    ids=["narrower", "same", "emptied", "renamed"],
)
async def test_holders_may_narrow_or_rename_their_role(
    client: httpx.AsyncClient, admin: Caller, held_role: uuid.UUID, changes: dict[str, Any]
) -> None:
    response = await patch(client, admin, held_role, **changes)
    assert response.status_code == 200, response.text


async def test_a_super_admin_may_widen_a_role_they_hold(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, held_role: uuid.UUID
) -> None:
    """Their access already covers everything, so nothing widens it."""
    await make_super_admin(db_session, admin)
    response = await patch(client, admin, held_role, permissions=[grant("users.view")])
    assert response.status_code == 200, response.text


async def test_internal_users_hold_the_employee_template(
    client: httpx.AsyncClient, db_session: AsyncSession, group_admin: Caller
) -> None:
    """Every internal account holds `employee` implicitly, so none may widen it alone."""
    role_id = await template_id(db_session, EMPLOYEE)
    current = [grant("employees.directory.view"), grant("organizations.view")]
    response = await patch(
        client, group_admin, role_id, permissions=[*current, grant("employees.view", "own")]
    )
    assert error_code(response) == (403, "access.self_grant")
