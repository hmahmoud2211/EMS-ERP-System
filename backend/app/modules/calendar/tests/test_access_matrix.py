"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Changing an event takes more than its route's `calendar.view`: here the planner also holds
`calendar.events.create`, for their own event. `test_visibility.py` covers who may change which.
"""

import uuid

import httpx
import pytest

from app.modules.calendar.permissions import EVENTS_CREATE, PERMISSIONS
from app.modules.calendar.routers import ROUTERS
from app.modules.calendar.tests.endpoints import (
    ENDPOINTS,
    CalendarEndpoint,
    CalendarRecords,
    calendar_records,
    placeholder_records,
)
from app.modules.calendar.tests.support import Agenda
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, send

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
ON_RECORDS = [each for each in ENDPOINTS if each.kind == "record" or each.parent]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(agenda: Agenda) -> CalendarRecords:
    return await calendar_records(agenda)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 17


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: CalendarEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: CalendarEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_is_enough(
    client: httpx.AsyncClient, agenda: Agenda, records: CalendarRecords, endpoint: CalendarEndpoint
) -> None:
    caller = agenda.caller(records.planner, endpoint.permission, EVENTS_CREATE)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, agenda: Agenda, records: CalendarRecords, endpoint: CalendarEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = agenda.caller(records.planner, *others)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    agenda: Agenda,
    elsewhere: Agenda,
    records: CalendarRecords,
    endpoint: CalendarEndpoint,
) -> None:
    agenda.caller(records.planner, *ALL_PERMISSIONS)
    caller = Caller(records.planner.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    agenda: Agenda,
    elsewhere: Agenda,
    records: CalendarRecords,
    endpoint: CalendarEndpoint,
) -> None:
    theirs = await calendar_records(elsewhere)
    caller = agenda.caller(records.planner, *ALL_PERMISSIONS)
    response = await send(client, endpoint, caller.headers, theirs)
    assert error_code(response) == (404, "not_found")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: CalendarRecords,
    endpoint: CalendarEndpoint,
    scope: DataScope,
) -> None:
    """Work calendars and holidays are the organization's: a narrow grant reads them, and changes
    nothing. A meeting with the people one invites needs no more than that."""
    caller = agenda.caller(records.planner, endpoint.permission, EVENTS_CREATE, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.resource in {"work_calendar", "holiday"} and endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    else:
        assert response.status_code in {200, 201}, response.text
