"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import re
import uuid

import httpx
import pytest
from sqlalchemy import update

from app.modules.attendance.tests.support import day
from app.modules.calendar.tests.support import Agenda
from app.modules.timesheets.models import ActivityCode
from app.modules.timesheets.permissions import REOPEN, VIEW
from app.modules.timesheets.routers import ROUTERS
from app.modules.timesheets.tests.endpoints import (
    ENDPOINTS,
    OWN_ENDPOINTS,
    SheetEndpoint,
    SheetRecords,
    placeholder_records,
    sheet_records,
)
from app.modules.timesheets.tests.support import (
    ACTIVITIES,
    ALL_PERMISSIONS,
    BOARD,
    SHEETS,
    WEEKS,
    Office,
    worked,
)
from app.shared.services.scope import DataScope, Reach
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

ON_RECORDS = [each for each in (*ENDPOINTS, *OWN_ENDPOINTS) if each.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
with_own = pytest.mark.parametrize("endpoint", [*ENDPOINTS, *OWN_ENDPOINTS], ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(office: Office) -> SheetRecords:
    """At the time that `office` keeps."""
    return await sheet_records(office.agenda)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    table = {
        (each.method, re.sub(r"\d{4}-\d{2}-\d{2}", "{id}", each.path)): each.permission
        for each in (*ENDPOINTS, *OWN_ENDPOINTS)
    }
    assert table == declared_routes(ROUTERS)
    assert (len(ENDPOINTS), len(OWN_ENDPOINTS)) == (10, 8)


@with_own
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: SheetEndpoint) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@with_own
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: SheetEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, agenda: Agenda, records: SheetRecords, endpoint: SheetEndpoint
) -> None:
    caller = agenda.caller(await agenda.person(), endpoint.permission)
    if endpoint.path.endswith("/activate"):
        await agenda.session.execute(update(ActivityCode).values(status="inactive"))
        await agenda.session.commit()
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, agenda: Agenda, records: SheetRecords, endpoint: SheetEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = agenda.caller(await agenda.person(), *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@with_own
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    hr: Caller,
    elsewhere: Agenda,
    records: SheetRecords,
    endpoint: SheetEndpoint,
) -> None:
    caller = Caller(hr.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    office: Office, hr: Caller, elsewhere: Agenda, endpoint: SheetEndpoint
) -> None:
    theirs = await sheet_records(elsewhere)
    response = await send(office.client, endpoint, hr.headers, theirs)
    assert error_code(response) == (404, "not_found")


async def test_lists_show_only_the_active_organization(
    office: Office, hr: Caller, records: SheetRecords, elsewhere: Agenda
) -> None:
    theirs = await sheet_records(elsewhere)
    for url, resource in ((ACTIVITIES, "activity_code"), (SHEETS, "timesheet")):
        ids = {each["id"] for each in (await office.get(url, hr))["items"]}
        assert str(records.id_of(resource)) in ids
        assert str(theirs.id_of(resource)) not in ids
    board = (await office.get(BOARD, hr, date=str(day(0))))["items"]
    people = {each["employee"]["id"] for each in board}
    assert str(records.person.employee_id) in people
    assert str(theirs.person.employee_id) not in people


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: SheetRecords,
    endpoint: SheetEndpoint,
    scope: DataScope,
) -> None:
    """It shows which day a week begins, which is nobody's, and nobody's sheets. Changing what
    applies to everyone needs an organization-wide grant (D-072)."""
    caller = agenda.caller(await agenda.person(), *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission == REOPEN:
        assert error_code(response) == (404, "not_found")
    elif endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource == "settings":
        assert response.status_code == 200
    else:
        assert response.json()["items"] == []


async def test_a_narrow_grant_shows_the_sheets_of_those_it_reaches(
    office: Office, records: SheetRecords
) -> None:
    unseen = await sheet_records(office.agenda)
    caller = office.agenda.caller(
        await office.person(),
        *ALL_PERMISSIONS,
        scope=DataScope.TEAM,
        reach=Reach(employee_ids=frozenset({records.person.employee_id})),
    )
    sheets = (await office.get(SHEETS, caller))["items"]
    assert [each["id"] for each in sheets] == [str(records.timesheet_id)]
    [of_one] = (await office.get(BOARD, caller, date=str(day(0))))["items"]
    assert of_one["employee"]["id"] == str(records.person.employee_id)
    hidden = {"id": str(unseen.timesheet_id), "version": 1}
    for response in (
        await office.client.get(f"{SHEETS}/{unseen.timesheet_id}", headers=caller.headers),
        await office.act(caller, hidden, "reopen", reason="Synthetic"),
    ):
        assert error_code(response) == (404, "not_found")


async def test_seeing_a_sheet_and_opening_it_again_reach_as_far_as_each_is_given(
    office: Office, records: SheetRecords
) -> None:
    """Seen by the one, and not to be opened by the other."""
    manager = await office.person()
    office.agenda.caller(manager, VIEW)
    caller = office.agenda.caller(manager, REOPEN, scope=DataScope.TEAM, reach=Reach())
    sheet = {"id": str(records.timesheet_id), "version": 1}
    assert (await office.read(caller, sheet))["status"] == "approved"
    refused = await office.act(caller, sheet, "reopen", reason="Synthetic")
    assert error_code(refused) == (404, "not_found")


async def test_what_a_sheet_names_cannot_come_from_another_organization(
    office: Office, elsewhere: Agenda
) -> None:
    person, own = await office.person(), await office.activity()
    theirs = await sheet_records(elsewhere)
    center = await elsewhere.staff.factories.cost_centers.create(
        elsewhere.session, organization_id=elsewhere.organization_id
    )
    center_id = str(center.id)
    await elsewhere.session.commit()
    for entry, field in (
        (worked(theirs.used_activity_id), "activity_code_id"),
        (worked(own, cost_center_id=center_id), "cost_center_id"),
    ):
        refused = await office.save(person, entry)
        assert field_errors(refused) == {(f"entries.0.{field}", "invalid_reference")}


async def test_a_member_who_is_no_employee_has_no_weeks(office: Office) -> None:
    caller = Caller(office.agenda.records.user_id, office.organization_id)
    response = await office.client.get(f"{WEEKS}/{day(0)}", headers=caller.headers)
    assert error_code(response) == (404, "not_found")
