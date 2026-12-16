"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import update

from app.modules.attendance.models import Shift, WorkSchedule
from app.modules.attendance.permissions import RECORDS_MANAGE
from app.modules.attendance.routers import ROUTERS
from app.modules.attendance.tests.endpoints import (
    ENDPOINTS,
    OWN_ENDPOINTS,
    AttendanceEndpoint,
    AttendanceRecords,
    attendance_records,
    placeholder_records,
)
from app.modules.attendance.tests.support import (
    ALL_PERMISSIONS,
    SCHEDULE_ASSIGNMENTS,
    SHIFT_ASSIGNMENTS,
    WORK_DAYS,
    Workforce,
    day,
)
from app.modules.attendance.tests.timeclock import (
    BOARD,
    CORRECTIONS,
    OVERTIME_REQUESTS,
    REPORT,
    SETTINGS,
)
from app.shared.services.scope import DataScope, Reach
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

# One row per employee, whom `test_attendance_days_api.py` looks for.
OF_EMPLOYEES = (BOARD, REPORT)
LISTS = [
    each for each in ENDPOINTS if each.kind == "list" and each.path not in {*OF_EMPLOYEES, SETTINGS}
]
ON_RECORDS = [each for each in (*ENDPOINTS, *OWN_ENDPOINTS) if each.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
with_own = pytest.mark.parametrize("endpoint", [*ENDPOINTS, *OWN_ENDPOINTS], ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(workforce: Workforce) -> AttendanceRecords:
    return await attendance_records(workforce)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    table = {e.route: e.permission for e in (*ENDPOINTS, *OWN_ENDPOINTS)}
    assert table == declared_routes(ROUTERS)
    assert (len(ENDPOINTS), len(OWN_ENDPOINTS)) == (31, 15)


@with_own
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: AttendanceEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@with_own
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: AttendanceEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: AttendanceRecords,
    endpoint: AttendanceEndpoint,
) -> None:
    caller = workforce.caller(await workforce.person(), endpoint.permission)
    if endpoint.path.endswith("/activate"):
        for model in (Shift, WorkSchedule):
            await workforce.session.execute(update(model).values(status="inactive"))
        await workforce.session.commit()
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: AttendanceRecords,
    endpoint: AttendanceEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = workforce.caller(await workforce.person(), *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@with_own
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    planner: Caller,
    elsewhere: Workforce,
    records: AttendanceRecords,
    endpoint: AttendanceEndpoint,
) -> None:
    caller = Caller(planner.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    planner: Caller,
    elsewhere: Workforce,
    endpoint: AttendanceEndpoint,
) -> None:
    theirs = await attendance_records(elsewhere)
    response = await send(client, endpoint, planner.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", LISTS, ids=endpoint_id)
async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient,
    planner: Caller,
    records: AttendanceRecords,
    elsewhere: Workforce,
    endpoint: AttendanceEndpoint,
) -> None:
    theirs = await attendance_records(elsewhere)
    response = await client.get(endpoint.url(), headers=planner.headers, params={"limit": 100})
    ids = {item["id"] for item in response.json()["items"]}
    assert str(records.id_of(endpoint.resource)) in ids
    assert str(theirs.id_of(endpoint.resource)) not in ids


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach(
    client: httpx.AsyncClient,
    workforce: Workforce,
    records: AttendanceRecords,
    endpoint: AttendanceEndpoint,
    scope: DataScope,
) -> None:
    """It shows the organization's shifts, schedules, and settings, which are nobody's, and nobody's
    days. Changing what applies to everyone needs an organization-wide grant (D-072)."""
    caller = workforce.caller(await workforce.person(), *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission == RECORDS_MANAGE:
        assert error_code(response) == (422, "validation_error")  # Nobody in reach.
    elif endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource in {"shift", "work_schedule", "settings"}:
        assert response.status_code == 200
    elif endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


async def test_a_narrow_grant_shows_the_days_of_those_it_reaches(
    client: httpx.AsyncClient, workforce: Workforce, records: AttendanceRecords
) -> None:
    unseen = await attendance_records(workforce)
    caller = workforce.caller(
        await workforce.person(),
        *ALL_PERMISSIONS,
        scope=DataScope.TEAM,
        reach=Reach(employee_ids=frozenset({records.person.employee_id})),
    )
    for url, resource in (
        (SCHEDULE_ASSIGNMENTS, "schedule_assignment"),
        (SHIFT_ASSIGNMENTS, "shift_assignment"),
        (CORRECTIONS, "correction"),
        (OVERTIME_REQUESTS, "overtime_request"),
    ):
        listed = await client.get(url, headers=caller.headers)
        assert [item["id"] for item in listed.json()["items"]] == [str(records.id_of(resource))]
    endpoint = next(each for each in ENDPOINTS if each.path == WORK_DAYS)
    assert (await send(client, endpoint, caller.headers, records)).status_code == 200
    hidden = await send(client, endpoint, caller.headers, unseen)
    assert error_code(hidden) == (404, "not_found")


def _schedule_body(of: AttendanceRecords, **changes: Any) -> dict[str, Any]:
    body = {
        "employee_ids": [str(of.person.employee_id)],
        "work_schedule_id": str(of.work_schedule_id),
        "starts_on": day(30).isoformat(),
    }
    return body | changes


async def test_what_is_given_cannot_come_from_another_organization(
    client: httpx.AsyncClient, planner: Caller, records: AttendanceRecords, elsewhere: Workforce
) -> None:
    theirs = await attendance_records(elsewhere)
    location = str(elsewhere.records.business_location_id)
    last = {"ends_on": day(30).isoformat()}
    shift = _schedule_body(records, shift_id=str(records.shift_id), **last)
    del shift["work_schedule_id"]
    employee = [str(theirs.person.employee_id)]
    cases: list[tuple[str, dict[str, Any], str]] = [
        (SCHEDULE_ASSIGNMENTS, {"work_schedule_id": str(theirs.work_schedule_id)}, ""),
        (SCHEDULE_ASSIGNMENTS, {"business_location_id": location}, ""),
        (SCHEDULE_ASSIGNMENTS, {"employee_ids": employee}, ".0"),
        (SHIFT_ASSIGNMENTS, {"shift_id": str(theirs.shift_id)}, ""),
        (SHIFT_ASSIGNMENTS, {"business_location_id": location}, ""),
        (SHIFT_ASSIGNMENTS, {"employee_ids": employee}, ".0"),
    ]
    for url, change, index in cases:
        body = (_schedule_body(records) if url == SCHEDULE_ASSIGNMENTS else shift) | change
        refused = await client.post(url, headers=planner.headers, json=body)
        assert error_code(refused) == (422, "validation_error"), change
        assert field_errors(refused) == {(f"{next(iter(change))}{index}", "invalid_reference")}
