"""Every endpoint: authentication, permission denial, and organization isolation (Phase 1 exit).

Each test runs once per endpoint of the module. `endpoints.py` lists them, and the first test
checks that the list matches the module's routes and their declared permissions.
"""

import uuid
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.modules.access.routers import ROUTERS
from app.modules.access.tests.conftest import ALL_PERMISSIONS
from app.modules.access.tests.endpoints import (
    ASSIGNMENTS,
    ENDPOINTS,
    ROLES,
    UNSCOPED,
    AccessEndpoint,
    new_assignment,
    new_role,
    placeholder_records,
)
from app.modules.access.tests.factories import AccessRecords
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]
SUCCESS = {
    f"POST {ROLES}": 201,
    f"DELETE {ROLES}/{{id}}": 204,
    f"POST {ASSIGNMENTS}": 201,
}
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 10


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: AccessEndpoint) -> None:
    response = await send(
        client, endpoint, {"X-Organization-ID": str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (401, "authentication_required")
    assert response.headers["WWW-Authenticate"] == "Bearer"


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: AccessEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, endpoint: AccessEndpoint
) -> None:
    """The valid request succeeds, so the denials below are about access and nothing else."""
    caller = caller_with(grants, org_a.organization_id, endpoint.permission)
    response = await send(client, endpoint, caller.headers, org_a)
    assert response.status_code == SUCCESS.get(endpoint.name, 200), response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, endpoint: AccessEndpoint
) -> None:
    """Every other permission of the module, even group-wide, does not stand in for this one."""
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, org_a.organization_id, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, org_a)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, admin: Caller, org_b: AccessRecords, endpoint: AccessEndpoint
) -> None:
    """Naming another organization in `X-Organization-ID` grants nothing there."""
    response = await send(
        client, endpoint, Caller(admin.user_id, org_b.organization_id).headers, org_b
    )
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_reads_only_its_reach_and_changes_nothing(
    client: httpx.AsyncClient,
    grants: GrantTable,
    org_a: AccessRecords,
    endpoint: AccessEndpoint,
    scope: DataScope,
) -> None:
    """Without a reach (the caller works nowhere) a narrow grant shows no assignment; the
    catalogue and the roles have no data scope. Changes need an organization-wide grant (D-072).
    Reach itself: `test_resolver.py`."""
    caller = caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, org_a)
    if endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.permission in UNSCOPED:
        assert response.status_code == 200
    elif endpoint.kind == "list":
        assert response.status_code == 200
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, org_b: AccessRecords
) -> None:
    """Roles: the group-wide ones and A's own. Assignments: A's only."""
    roles = await client.get(ROLES, headers=admin.headers, params={"limit": 100})
    owners = {item["organization_id"] for item in roles.json()["items"]}
    assert owners == {None, str(org_a.organization_id)}

    assignments = await client.get(ASSIGNMENTS, headers=admin.headers, params={"limit": 100})
    assert [item["id"] for item in assignments.json()["items"]] == [str(org_a.assignment_id)]


@pytest.mark.parametrize("endpoint", RECORD_ENDPOINTS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    grants: GrantTable,
    admin: Caller,
    org_b: AccessRecords,
    endpoint: AccessEndpoint,
) -> None:
    """Another organization's role or assignment is `404`, as if it did not exist, and stays
    unchanged."""
    response = await send(client, endpoint, admin.headers, org_b)
    assert error_code(response) == (404, "not_found")

    admin_b = caller_with(grants, org_b.organization_id, *ALL_PERMISSIONS)
    role = await client.get(f"{ROLES}/{org_b.role_id}", headers=admin_b.headers)
    assert role.json()["version"] == 1
    assignment = await client.get(f"{ASSIGNMENTS}/{org_b.assignment_id}", headers=admin_b.headers)
    assert assignment.json()["revoked_at"] is None


async def test_creates_belong_to_the_active_organization(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, org_b: AccessRecords
) -> None:
    """The organization comes from the caller's context. The body cannot name one (SECURITY §6)."""
    smuggled = {"organization_id": str(org_b.organization_id)}
    for url, body in ((ROLES, new_role(org_a)), (ASSIGNMENTS, new_assignment(org_a))):
        refused = await client.post(url, headers=admin.headers, json=body | smuggled)
        assert field_errors(refused) == {("organization_id", "unknown_field")}
        created = await client.post(url, headers=admin.headers, json=body)
        assert created.status_code == 201, created.text
        assert created.json()["organization_id"] == str(org_a.organization_id)


@pytest.mark.parametrize(
    ("field", "body"),
    [
        ("role_id", lambda b: {"role_id": str(b.role_id)}),
        ("scope_id", lambda b: {"scope_type": "branch", "scope_id": str(b.branch_id)}),
        ("scope_id", lambda b: {"scope_type": "department", "scope_id": str(b.department_id)}),
    ],
    ids=["role", "branch", "department"],
)
async def test_cannot_assign_another_organizations_role_or_place(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: AccessRecords,
    org_b: AccessRecords,
    field: str,
    body: Callable[[AccessRecords], dict[str, Any]],
) -> None:
    """Another organization's role, branch, or department looks like one that doesn't exist."""
    payload = new_assignment(org_a) | body(org_b)
    response = await client.post(ASSIGNMENTS, headers=admin.headers, json=payload)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {(field, "invalid_reference")}
