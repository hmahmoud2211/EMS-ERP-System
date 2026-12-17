"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest
from sqlalchemy import update

from app.modules.attendance.tests.support import Workforce
from app.modules.leave.models import LeaveType
from app.modules.leave.permissions import BALANCES_ADJUST, REQUESTS_MANAGE
from app.modules.leave.routers import ROUTERS
from app.modules.leave.tests.desk import (
    ALL_PERMISSIONS,
    BALANCES,
    CALENDAR,
    LEDGER,
    REQUESTS,
    SETTINGS,
    Desk,
)
from app.modules.leave.tests.endpoints import (
    ENDPOINTS,
    OWN_ENDPOINTS,
    LeaveEndpoint,
    LeaveRecords,
    leave_records,
    placeholder_records,
)
from app.shared.services.scope import DataScope, Reach
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

# One row per employee, whom `test_balances_api.py` looks for.
LISTS = [
    each for each in ENDPOINTS if each.kind == "list" and each.path not in {BALANCES, SETTINGS}
]
ON_RECORDS = [each for each in (*ENDPOINTS, *OWN_ENDPOINTS) if each.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
with_own = pytest.mark.parametrize("endpoint", [*ENDPOINTS, *OWN_ENDPOINTS], ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(desk: Desk) -> LeaveRecords:
    """At the time that `desk` keeps."""
    return await leave_records(desk.workforce)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    table = {e.route: e.permission for e in (*ENDPOINTS, *OWN_ENDPOINTS)}
    assert table == declared_routes(ROUTERS)
    assert (len(ENDPOINTS), len(OWN_ENDPOINTS)) == (21, 9)


@with_own
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: LeaveEndpoint) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@with_own
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: LeaveEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: LeaveRecords,
    endpoint: LeaveEndpoint,
) -> None:
    caller = workforce.caller(await workforce.person(), endpoint.permission)
    if endpoint.path.endswith("/activate"):
        await workforce.session.execute(update(LeaveType).values(status="inactive"))
        await workforce.session.commit()
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: LeaveRecords,
    endpoint: LeaveEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = workforce.caller(await workforce.person(), *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@with_own
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    hr: Caller,
    elsewhere: Workforce,
    records: LeaveRecords,
    endpoint: LeaveEndpoint,
) -> None:
    caller = Caller(hr.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    desk: Desk, hr: Caller, elsewhere: Workforce, endpoint: LeaveEndpoint
) -> None:
    theirs = await leave_records(elsewhere)
    response = await send(desk.client, endpoint, hr.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", LISTS, ids=endpoint_id)
async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient,
    hr: Caller,
    records: LeaveRecords,
    elsewhere: Workforce,
    endpoint: LeaveEndpoint,
) -> None:
    theirs = await leave_records(elsewhere)
    response = await client.get(endpoint.url(), headers=hr.headers)
    ids = {item["id"] for item in response.json()["items"]}
    assert str(records.id_of(endpoint.resource)) in ids
    assert str(theirs.id_of(endpoint.resource)) not in ids


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: LeaveRecords,
    endpoint: LeaveEndpoint,
    scope: DataScope,
) -> None:
    """It shows the organization's types, policies, and leave year, which are nobody's, and
    nobody's leave. Changing what applies to everyone needs an organization-wide grant (D-072)."""
    caller = workforce.caller(await workforce.person(), *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission in {REQUESTS_MANAGE, BALANCES_ADJUST}:
        assert field_errors(response) == {("employee_id", "invalid_reference")}
    elif endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource in {"leave_type", "leave_policy", "settings"}:
        assert response.status_code == 200
    elif endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


async def test_a_narrow_grant_shows_the_leave_of_those_it_reaches(
    client: httpx.AsyncClient, workforce: Workforce, records: LeaveRecords
) -> None:
    unseen = await leave_records(workforce)
    caller = workforce.caller(
        await workforce.person(),
        *ALL_PERMISSIONS,
        scope=DataScope.TEAM,
        reach=Reach(employee_ids=frozenset({records.person.employee_id})),
    )
    for path, resource in (
        (REQUESTS, "leave_request"),
        (CALENDAR, "leave_request"),
        (LEDGER, "ledger_entry"),
    ):
        endpoint = next(each for each in ENDPOINTS if each.path == path)
        listed = await send(client, endpoint, caller.headers, records)
        assert [each["id"] for each in listed.json()["items"]] == [str(records.id_of(resource))]
    balances = await client.get(BALANCES, headers=caller.headers)
    [of_one] = balances.json()["items"]
    assert of_one["employee"]["id"] == str(records.person.employee_id)
    url = f"{BALANCES}/{unseen.person.employee_id}"
    hidden = await client.get(url, headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")


async def test_what_is_given_cannot_come_from_another_organization(
    desk: Desk, hr: Caller, records: LeaveRecords, elsewhere: Workforce
) -> None:
    theirs = await leave_records(elsewhere)
    by_path = {each.path: each for each in ENDPOINTS if each.method == "POST"}
    for path, foreign in (
        ("/api/v1/leave-policies", {"leave_type_id": str(theirs.leave_type_id)}),
        ("/api/v1/leave-entries", {"leave_type_id": str(theirs.unpaid_type_id)}),
        ("/api/v1/leave-entries", {"employee_id": str(theirs.person.employee_id)}),
        ("/api/v1/leave-adjustments", {"leave_type_id": str(theirs.leave_type_id)}),
        ("/api/v1/leave-adjustments", {"employee_id": str(theirs.person.employee_id)}),
    ):
        body = by_path[path].body
        assert body is not None
        key = {"Idempotency-Key": str(uuid.uuid7())}
        refused = await desk.post(path, hr, body(records) | foreign, **key)
        assert field_errors(refused) == {(next(iter(foreign)), "invalid_reference")}, path
