"""Every endpoint: authentication, permission denial, and organization isolation (Phase 1 exit).

Each test runs once per endpoint of the module. `endpoints.py` lists them, and the first test
checks that the list matches the module's routes and their declared permissions.
"""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee
from app.modules.employees.routers import ROUTERS
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.conftest import ALL_PERMISSIONS
from app.modules.employees.tests.endpoints import (
    EMPLOYEES,
    ENDPOINTS,
    LISTS,
    RECORD_ENDPOINTS,
    StaffEndpoint,
    new_hire,
    placeholder_records,
)
from app.modules.employees.tests.factories import StaffRecords
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]
SUCCESS = {"POST /api/v1/employees": 201, "DELETE /api/v1/employees/{id}": 204}


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 11


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: StaffEndpoint) -> None:
    response = await send(
        client, endpoint, {"X-Organization-ID": str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (401, "authentication_required")
    assert response.headers["WWW-Authenticate"] == "Bearer"


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: StaffEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    org_a: StaffRecords,
    endpoint: StaffEndpoint,
) -> None:
    """The valid request succeeds, so the denials below are about access and nothing else."""
    caller = caller_with(grants, org_a.organization_id, endpoint.permission)
    if endpoint.path.endswith("/reinstate"):
        await set_status(db_session, org_a.employee_id, "suspended")
    response = await send(client, endpoint, caller.headers, org_a)
    assert response.status_code == SUCCESS.get(endpoint.name, 200), response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, grants: GrantTable, org_a: StaffRecords, endpoint: StaffEndpoint
) -> None:
    """Every other permission of the module, even group-wide, does not stand in for this one."""
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, org_a.organization_id, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, org_a)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, admin: Caller, org_b: StaffRecords, endpoint: StaffEndpoint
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
    org_a: StaffRecords,
    endpoint: StaffEndpoint,
    scope: DataScope,
) -> None:
    """Without a reach (the caller works nowhere) a narrow grant shows nothing. Changes need an
    organization-wide grant, whatever the reach (D-072). Reach itself: `test_data_scopes.py`."""
    caller = caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, org_a)
    if endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.kind == "list":
        assert response.status_code == 200
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", LISTS, ids=endpoint_id)
async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: StaffRecords,
    org_b: StaffRecords,
    endpoint: StaffEndpoint,
) -> None:
    response = await client.get(endpoint.url(), headers=admin.headers, params={"limit": 100})
    assert response.status_code == 200
    assert {item["id"] for item in response.json()["items"]} == {str(org_a.employee_id)}


@pytest.mark.parametrize("endpoint", RECORD_ENDPOINTS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    admin: Caller,
    admin_b: Caller,
    org_b: StaffRecords,
    endpoint: StaffEndpoint,
) -> None:
    """Another organization's employee is `404`, as if they did not exist, and stays unchanged."""
    response = await send(client, endpoint, admin.headers, org_b)
    assert error_code(response) == (404, "not_found")

    record = await client.get(f"{EMPLOYEES}/{org_b.employee_id}", headers=admin_b.headers)
    assert record.status_code == 200
    assert (record.json()["version"], record.json()["status"]) == (1, "active")


async def test_creates_place_the_employee_in_the_active_organization(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    admin_b: Caller,
    org_a: StaffRecords,
    org_b: StaffRecords,
) -> None:
    """The organization comes from the caller's context. The body cannot name one (SECURITY §6)."""
    smuggled = new_hire(org_a) | {"organization_id": str(org_b.organization_id)}
    refused = await client.post(EMPLOYEES, headers=admin.headers, json=smuggled)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("organization_id", "unknown_field")}

    created = await client.post(EMPLOYEES, headers=admin.headers, json=new_hire(org_a))
    assert created.status_code == 201
    employee_id = uuid.UUID(created.json()["id"])
    employee = await db_session.get(Employee, employee_id)
    assert employee is not None
    assert employee.organization_id == org_a.organization_id
    other = await client.get(f"{EMPLOYEES}/{employee_id}", headers=admin_b.headers)
    assert other.status_code == 404


FOREIGN_REFERENCES = [
    ("branch_id", "branch"),
    ("department_id", "department"),
    ("team_id", "team"),
    ("job_position_id", "position"),
    ("manager_employee_id", "employee"),
]


@pytest.mark.parametrize(("field", "resource"), FOREIGN_REFERENCES)
@pytest.mark.parametrize("method", ["POST", "PATCH"])
async def test_cannot_link_to_another_organizations_records(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: StaffRecords,
    org_b: StaffRecords,
    method: str,
    field: str,
    resource: str,
) -> None:
    """A placement or manager in another organization looks like one that doesn't exist."""
    foreign = str(org_b.id_of(resource))
    if method == "POST":
        url, body = EMPLOYEES, new_hire(org_a) | {field: foreign}
    else:
        url, body = f"{EMPLOYEES}/{org_a.employee_id}", {"version": 1, field: foreign}
    response = await client.request(method, url, headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {(field, "invalid_reference")}
