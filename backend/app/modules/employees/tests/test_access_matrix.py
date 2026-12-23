"""Every endpoint: authentication, permission denial, and organization isolation (Phase 1 exit).

Each test runs once per endpoint of the module. `endpoints.py` lists them, and the first test
checks that the list matches the module's routes and their declared permissions.
"""

import uuid

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.employees import permissions
from app.modules.employees.models import (
    BankAccount,
    Employee,
    EmployeeSkill,
    EmploymentContract,
    EmploymentType,
    Skill,
)
from app.modules.employees.routers import ROUTERS
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.conftest import ALL_PERMISSIONS
from app.modules.employees.tests.endpoints import (
    EMPLOYEES,
    ENDPOINTS,
    IMPORT_FILE_ID,
    LISTS,
    ONBOARDINGS,
    OWN_ENDPOINTS,
    OWNED,
    PARTS,
    RECORD_ENDPOINTS,
    TYPES,
    StaffEndpoint,
    new_hire,
    placeholder_records,
)
from app.modules.employees.tests.factories import StaffRecords
from app.modules.employees.tests.imports import IMPORTS, placement_codes, upload
from app.modules.employees.tests.profiles import ProfileRecords
from app.shared.services.scope import DataScope, Reach
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send
from tests.support.imports import as_csv

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]
# Onboarding does what these guard too, so it needs them as well (D-100).
ALSO_NEEDED = {
    f"POST {ONBOARDINGS}": (permissions.CONTRACTS_MANAGE, permissions.PERSONAL_DETAILS_MANAGE)
}


def success_of(endpoint: StaffEndpoint) -> int:
    if endpoint.method == "DELETE":
        return 204
    return 201 if endpoint.method == "POST" and "/actions/" not in endpoint.path else 200


async def make_possible(
    session: AsyncSession, endpoint: StaffEndpoint, records: ProfileRecords
) -> None:
    """Some requests are valid only from another state than the fixtures'."""
    if endpoint.path.endswith("/reinstate"):
        await set_status(session, records.employee_id, "suspended")
    elif endpoint.path.endswith("/activate"):
        model = EmploymentType if endpoint.path.startswith(TYPES) else Skill
        await session.execute(update(model).values(status="inactive"))
        await session.commit()
    elif endpoint.path.endswith("/make-primary"):
        await session.execute(update(BankAccount).values(is_primary=False))
        await session.commit()
    elif endpoint.name == f"DELETE {TYPES}/{{id}}":
        await session.delete(await session.get_one(EmploymentContract, records.contract_id))
        await session.commit()
    elif (endpoint.method, endpoint.resource) in {("DELETE", "skill"), ("POST", "employee_skill")}:
        await session.delete(await session.get_one(EmployeeSkill, records.employee_skill_id))
        await session.commit()


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    table = [*ENDPOINTS, *OWN_ENDPOINTS]
    assert {e.route: e.permission for e in table} == declared_routes(ROUTERS)
    assert (len(ENDPOINTS), len(OWN_ENDPOINTS)) == (62, 5)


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
    storage: ObjectStorage,
    grants: GrantTable,
    profile_a: ProfileRecords,
    endpoint: StaffEndpoint,
) -> None:
    """The valid request succeeds, so the denials below are about access and nothing else."""
    needed = (endpoint.permission, *ALSO_NEEDED.get(endpoint.name, ()))
    caller = caller_with(grants, profile_a.organization_id, *needed)
    await make_possible(db_session, endpoint, profile_a)
    if endpoint.path.startswith(IMPORTS):
        codes = await placement_codes(db_session, profile_a)
        new = {"employee_code": "SYN-NEW", "full_name_en": "Synthetic", "joined_on": "2026-03-01"}
        await upload(db_session, storage, caller, as_csv(new | codes), id=IMPORT_FILE_ID)
    response = await send(client, endpoint, caller.headers, profile_a)
    assert response.status_code == success_of(endpoint), response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    grants: GrantTable,
    profile_a: ProfileRecords,
    endpoint: StaffEndpoint,
) -> None:
    """Every other permission of the module, even group-wide, does not stand in for this one."""
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, profile_a.organization_id, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, profile_a)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, hr: Caller, profile_b: ProfileRecords, endpoint: StaffEndpoint
) -> None:
    """Naming another organization in `X-Organization-ID` grants nothing there."""
    response = await send(
        client, endpoint, Caller(hr.user_id, profile_b.organization_id).headers, profile_b
    )
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_reads_only_its_reach_and_changes_nothing(
    client: httpx.AsyncClient,
    grants: GrantTable,
    profile_a: ProfileRecords,
    endpoint: StaffEndpoint,
    scope: DataScope,
) -> None:
    """Without a reach (the caller works nowhere) a narrow grant shows nobody, and nothing of
    theirs. The organization's lists belong to no place, so it shows them. Changes need an
    organization-wide grant, whatever the reach (D-072). Reach itself: `test_data_scopes.py`."""
    caller = caller_with(grants, profile_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, profile_a)
    if endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource in {"employment_type", "skill"}:
        assert response.status_code == 200
    elif endpoint.kind == "list" and endpoint.parent is None:
        assert response.status_code == 200
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("resource", PARTS)
async def test_a_narrow_grant_shows_what_belongs_to_the_employees_it_reaches(
    client: httpx.AsyncClient, grants: GrantTable, profile_a: ProfileRecords, resource: str
) -> None:
    caller = Caller(uuid.uuid7(), profile_a.organization_id)
    url = PARTS[resource].format(parent=profile_a.colleague_id)
    for reached, status in ((profile_a.colleague_id, 200), (profile_a.employee_id, 404)):
        reach = Reach(employee_ids=frozenset({reached}))
        for permission in ALL_PERMISSIONS:
            grants.grant(
                caller.user_id,
                caller.organization_id,
                permission,
                scope=DataScope.TEAM,
                reach=reach,
            )
        assert (await client.get(url, headers=caller.headers)).status_code == status


@pytest.mark.parametrize("endpoint", LISTS, ids=endpoint_id)
async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient,
    hr: Caller,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
    endpoint: StaffEndpoint,
) -> None:
    params = {"limit": 100} if endpoint.parent is None else None
    response = await client.get(endpoint.url(profile_a), headers=hr.headers, params=params)
    assert response.status_code == 200
    expected = {profile_a.id_of(endpoint.resource)}
    if endpoint.resource == "employee":
        expected.add(profile_a.colleague_id)
    assert {uuid.UUID(item["id"]) for item in response.json()["items"]} == expected


@pytest.mark.parametrize("endpoint", [*RECORD_ENDPOINTS, *OWNED], ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    hr: Caller,
    hr_b: Caller,
    profile_b: ProfileRecords,
    endpoint: StaffEndpoint,
) -> None:
    """Another organization's employee is `404`, as if they did not exist, and so is what belongs
    to them. Nothing changes."""
    response = await send(client, endpoint, hr.headers, profile_b)
    assert error_code(response) == (404, "not_found")

    employee = await client.get(f"{EMPLOYEES}/{profile_b.employee_id}", headers=hr_b.headers)
    assert (employee.json()["version"], employee.json()["status"]) == (1, "active")
    for resource, path in PARTS.items():
        url = path.format(parent=profile_b.colleague_id)
        (item,) = (await client.get(url, headers=hr_b.headers)).json()["items"]
        assert (item["id"], item["version"]) == (str(profile_b.id_of(resource)), 1)


@pytest.mark.parametrize(
    "endpoint", [endpoint for endpoint in OWNED if endpoint.kind == "record"], ids=endpoint_id
)
async def test_a_record_is_reached_only_through_its_own_employee(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords, endpoint: StaffEndpoint
) -> None:
    """Naming another employee of the same organization finds nothing of the colleague's."""
    url = endpoint.url(profile_a).replace(str(profile_a.colleague_id), str(profile_a.employee_id))
    response = await client.request(
        endpoint.method, url, headers=hr.headers, json=endpoint.payload(profile_a)
    )
    assert error_code(response) == (404, "not_found")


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
