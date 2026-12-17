"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest

from app.modules.calendar.tests.support import Agenda
from app.modules.communication.permissions import VIEW
from app.modules.communication.routers import ROUTERS
from app.modules.communication.tests.endpoints import (
    ENDPOINTS,
    AnnouncementEndpoint,
    AnnouncementRecords,
    announcement_records,
    placeholder_records,
)
from app.modules.communication.tests.support import (
    ALL_PERMISSIONS,
    ANNOUNCEMENTS,
    ENGLISH,
    MANAGED,
    Board,
)
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

ON_RECORDS = [each for each in ENDPOINTS if each.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(agenda: Agenda) -> AnnouncementRecords:
    return await announcement_records(agenda)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {each.route: each.permission for each in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 8


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: AnnouncementEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: AnnouncementEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: AnnouncementRecords,
    endpoint: AnnouncementEndpoint,
) -> None:
    caller = agenda.caller(await agenda.person(), endpoint.permission)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: AnnouncementRecords,
    endpoint: AnnouncementEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = agenda.caller(await agenda.person(), *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    publisher: Caller,
    elsewhere: Agenda,
    records: AnnouncementRecords,
    endpoint: AnnouncementEndpoint,
) -> None:
    caller = Caller(publisher.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    publisher: Caller,
    elsewhere: Agenda,
    endpoint: AnnouncementEndpoint,
) -> None:
    theirs = await announcement_records(elsewhere)
    response = await send(client, endpoint, publisher.headers, theirs)
    assert error_code(response) == (404, "not_found")


async def test_lists_show_only_the_active_organization(
    board: Board, publisher: Caller, records: AnnouncementRecords, elsewhere: Agenda
) -> None:
    theirs = await announcement_records(elsewhere)
    for url in (ANNOUNCEMENTS, MANAGED):
        ids = {each["id"] for each in (await board.get(url, publisher))["items"]}
        assert str(records.published_id) in ids
        assert str(theirs.published_id) not in ids


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: AnnouncementRecords,
    endpoint: AnnouncementEndpoint,
    scope: DataScope,
) -> None:
    """It reads what is for them, whatever the scope, and writes to nobody."""
    caller = agenda.caller(await agenda.person(), *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission == VIEW:
        assert response.status_code == 200
    elif endpoint.method == "GET":
        assert response.json()["items"] == []
    elif endpoint.resource == "draft" and endpoint.kind == "record":
        assert error_code(response) == (404, "not_found")  # They can't even read it.
    else:
        assert error_code(response) == (403, "permission_denied")


async def test_whom_it_is_for_cannot_come_from_another_organization(
    board: Board, publisher: Caller, elsewhere: Agenda
) -> None:
    body = ENGLISH | {"department_id": str(elsewhere.records.department_id)}
    refused = await board.post(ANNOUNCEMENTS, publisher, body)
    assert field_errors(refused) == {("department_id", "invalid_reference")}
