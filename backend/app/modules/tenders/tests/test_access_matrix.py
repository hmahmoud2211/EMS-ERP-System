"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Callers here hold `tenders.view` beside the endpoint's own permission, and `crm.view` to choose the
issuer. `test_scopes.py` covers who sees which.
"""

import uuid

import httpx
import pytest

from app.modules.sales.tests.support import reach_of
from app.modules.tenders.permissions import VIEW
from app.modules.tenders.routers import ROUTERS
from app.modules.tenders.tests.endpoints import (
    ENDPOINTS,
    TenderEndpoint,
    TenderRecords,
    placeholder_records,
    tender_records,
)
from app.modules.tenders.tests.support import ALL_PERMISSIONS, Tendering
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, send

ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
CHANGES = [e for e in ENDPOINTS if e.permission != VIEW and e.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def records(tendering: Tendering) -> TenderRecords:
    return await tender_records(tendering, await tendering.person())


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 14


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: TenderEndpoint) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: TenderEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_and_tenders_view_are_enough(
    client: httpx.AsyncClient,
    tendering: Tendering,
    records: TenderRecords,
    endpoint: TenderEndpoint,
) -> None:
    caller = tendering.caller(await tendering.person(), VIEW, "crm.view", endpoint.permission)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    tendering: Tendering,
    records: TenderRecords,
    endpoint: TenderEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = tendering.caller(await tendering.person(), *others, "crm.view")
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: Tendering,
    records: TenderRecords,
    endpoint: TenderEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.office.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Tendering, endpoint: TenderEndpoint
) -> None:
    theirs = await tender_records(elsewhere, await elsewhere.person())
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", [*ON_RECORDS, ENDPOINTS[0], ENDPOINTS[10]], ids=endpoint_id)
async def test_somebody_elses_tender_looks_missing(
    client: httpx.AsyncClient,
    tendering: Tendering,
    records: TenderRecords,
    endpoint: TenderEndpoint,
) -> None:
    person = await tendering.person()
    caller = tendering.caller(person, VIEW, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", CHANGES, ids=endpoint_id)
async def test_seeing_a_tender_is_not_enough_to_change_it(
    client: httpx.AsyncClient,
    tendering: Tendering,
    records: TenderRecords,
    endpoint: TenderEndpoint,
) -> None:
    person = await tendering.person()
    tendering.caller(person, VIEW)
    caller = tendering.caller(person, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")
