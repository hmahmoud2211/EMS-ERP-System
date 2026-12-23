"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Reading a quotation needs membership alone: its own rules decide, so that its approvers read it.
Callers here hold `sales.view` beside the endpoint's own permission, and `crm.view` to choose the
customer. `test_scopes.py` covers who sees which.
"""

import uuid

import httpx
import pytest

from app.integrations.object_storage import ObjectStorage
from app.modules.sales.permissions import VIEW
from app.modules.sales.routers import ROUTERS
from app.modules.sales.tests.endpoints import (
    ENDPOINTS,
    NEEDS_AN_APPROVAL,
    SalesEndpoint,
    SalesRecords,
    placeholder_records,
    sales_records,
)
from app.modules.sales.tests.support import ALL_PERMISSIONS, Quoting, reach_of
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send

PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
CHANGES = [e for e in PROTECTED if e.permission != VIEW and e.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
each_protected = pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)


@pytest.fixture
async def records(quoting: Quoting, storage: ObjectStorage) -> SalesRecords:
    """The quotation's PDF goes to the run's bucket."""
    return await sales_records(quoting, await quoting.person())


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 21


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: SalesEndpoint) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: SalesEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_and_sales_view_are_enough(
    client: httpx.AsyncClient, quoting: Quoting, records: SalesRecords, endpoint: SalesEndpoint
) -> None:
    codes = [VIEW, "crm.view"] + ([] if endpoint.permission == MEMBER else [endpoint.permission])
    caller = quoting.caller(await quoting.person(), *codes)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path == NEEDS_AN_APPROVAL:
        assert error_code(response) == (409, "invalid_state_transition")
    else:
        assert response.status_code in {200, 201, 204}, response.text


@each_protected
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, quoting: Quoting, records: SalesRecords, endpoint: SalesEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = quoting.caller(await quoting.person(), *others, "crm.view")
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: Quoting,
    records: SalesRecords,
    endpoint: SalesEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Quoting, endpoint: SalesEndpoint
) -> None:
    theirs = await sales_records(elsewhere, await elsewhere.person())
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", [*ON_RECORDS, ENDPOINTS[0]], ids=endpoint_id)
async def test_somebody_elses_quotation_looks_missing(
    client: httpx.AsyncClient, quoting: Quoting, records: SalesRecords, endpoint: SalesEndpoint
) -> None:
    person = await quoting.person()
    codes = [VIEW] + ([] if endpoint.permission == MEMBER else [endpoint.permission])
    caller = quoting.caller(person, *codes, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", CHANGES, ids=endpoint_id)
async def test_seeing_a_quotation_is_not_enough_to_change_it(
    client: httpx.AsyncClient, quoting: Quoting, records: SalesRecords, endpoint: SalesEndpoint
) -> None:
    person = await quoting.person()
    quoting.caller(person, VIEW)
    caller = quoting.caller(person, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")
