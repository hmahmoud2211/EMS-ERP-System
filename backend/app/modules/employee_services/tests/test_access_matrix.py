"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest

from app.modules.calendar.tests.support import Agenda
from app.modules.employee_services.routers import ROUTERS
from app.modules.employee_services.tests.endpoints import (
    ENDPOINTS,
    OWN_ENDPOINTS,
    ServiceEndpoint,
    ServiceRecords,
    placeholder_records,
    service_records,
)
from app.modules.employee_services.tests.support import (
    ALL_PERMISSIONS,
    ORDERS,
    OWN_ORDERS,
    SERVICES,
    Counter,
)
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send

ON_RECORDS = [each for each in (*ENDPOINTS, *OWN_ENDPOINTS) if each.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
with_own = pytest.mark.parametrize("endpoint", [*ENDPOINTS, *OWN_ENDPOINTS], ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(agenda: Agenda) -> ServiceRecords:
    return await service_records(agenda)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    table = {each.route: each.permission for each in (*ENDPOINTS, *OWN_ENDPOINTS)}
    assert table == declared_routes(ROUTERS)
    assert (len(ENDPOINTS), len(OWN_ENDPOINTS)) == (9, 3)


@with_own
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: ServiceEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@with_own
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: ServiceEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, agenda: Agenda, records: ServiceRecords, endpoint: ServiceEndpoint
) -> None:
    caller = agenda.caller(await agenda.person(), endpoint.permission)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, agenda: Agenda, records: ServiceRecords, endpoint: ServiceEndpoint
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
    records: ServiceRecords,
    endpoint: ServiceEndpoint,
) -> None:
    caller = Caller(hr.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, hr: Caller, elsewhere: Agenda, endpoint: ServiceEndpoint
) -> None:
    theirs = await service_records(elsewhere)
    response = await send(client, endpoint, hr.headers, theirs)
    assert error_code(response) == (404, "not_found")


async def test_lists_show_only_the_active_organization(
    counter: Counter, hr: Caller, records: ServiceRecords, elsewhere: Agenda
) -> None:
    theirs = await service_records(elsewhere)
    for url, resource in ((SERVICES, "service"), (ORDERS, "order")):
        ids = {each["id"] for each in (await counter.get(url, hr))["items"]}
        assert str(records.id_of(resource)) in ids
        assert str(theirs.id_of(resource)) not in ids


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach(
    client: httpx.AsyncClient,
    agenda: Agenda,
    records: ServiceRecords,
    endpoint: ServiceEndpoint,
    scope: DataScope,
) -> None:
    """It shows nobody's orders. What can be asked for is everybody's: its set-up is read by whoever
    sees any order, and changed only with an organization-wide grant (D-072)."""
    caller = agenda.caller(await agenda.person(), *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.resource == "service":
        assert response.status_code == (200 if endpoint.method == "GET" else 403)
    elif endpoint.kind == "record":
        assert error_code(response) == (404, "not_found")
    else:
        assert response.json()["items"] == []


async def test_what_a_service_names_cannot_come_from_another_organization(
    counter: Counter, hr: Caller, records: ServiceRecords, elsewhere: Agenda
) -> None:
    theirs = await service_records(elsewhere)
    own = {
        "request_type_id": str(records.request_type_id),
        "category": "other",
        "department_id": str(records.department_id),
    }
    for field in ("request_type_id", "department_id"):
        foreign = {field: str(getattr(theirs, field))}
        refused = await counter.post(SERVICES, hr, own | foreign)
        assert field_errors(refused) == {(field, "invalid_reference")}
    moved = {"version": 1, "department_id": str(theirs.department_id)}
    url = f"{SERVICES}/{records.service_id}"
    refused = await counter.client.patch(url, headers=hr.headers, json=moved)
    assert field_errors(refused) == {("department_id", "invalid_reference")}


async def test_one_s_own_in_one_organization_is_not_shown_in_another(
    counter: Counter, records: ServiceRecords, elsewhere: Agenda
) -> None:
    """Nobody has two organizations' orders by having two accounts' worth of rights."""
    there = await service_records(elsewhere)
    for record, caller in (
        (records, Caller(there.person.user_id, elsewhere.organization_id)),
        (there, Caller(records.person.user_id, counter.organization_id)),
    ):
        hidden = await counter.client.get(f"{OWN_ORDERS}/{record.order_id}", headers=caller.headers)
        assert error_code(hidden) == (404, "not_found")
