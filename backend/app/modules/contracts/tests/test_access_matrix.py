"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Reading a contract and its variations needs membership alone: its own rules decide, so that their
approvers read them. Callers here hold `contracts.view` beside the endpoint's own permission, and
`crm.view` and `sales.view` to convert a quotation. `test_scopes.py` covers who sees which.
"""

import uuid

import httpx
import pytest

from app.modules.contracts.permissions import VIEW
from app.modules.contracts.routers import ROUTERS
from app.modules.contracts.tests.endpoints import (
    ENDPOINTS,
    NEEDS_AN_APPROVAL,
    ContractEndpoint,
    ContractRecords,
    contract_records,
    placeholder_records,
)
from app.modules.contracts.tests.support import ALL_PERMISSIONS, Contracting
from app.modules.sales.tests.support import reach_of
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send

PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
CHANGES = [e for e in PROTECTED if e.permission != VIEW and e.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
each_protected = pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)


@pytest.fixture
async def records(contracting: Contracting) -> ContractRecords:
    return await contract_records(contracting, await contracting.person())


def _codes(endpoint: ContractEndpoint) -> list[str]:
    return [VIEW] + ([] if endpoint.permission == MEMBER else [endpoint.permission])


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 26


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: ContractEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: ContractEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_and_contracts_view_are_enough(
    client: httpx.AsyncClient,
    contracting: Contracting,
    records: ContractRecords,
    endpoint: ContractEndpoint,
) -> None:
    person = await contracting.person()
    caller = contracting.caller(person, *_codes(endpoint), "crm.view", "sales.view")
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path in NEEDS_AN_APPROVAL:
        assert error_code(response) == (409, "invalid_state_transition")
    else:
        assert response.status_code in {200, 201, 204}, response.text


@each_protected
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    contracting: Contracting,
    records: ContractRecords,
    endpoint: ContractEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = contracting.caller(await contracting.person(), *others, "crm.view", "sales.view")
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: Contracting,
    records: ContractRecords,
    endpoint: ContractEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.office.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Contracting, endpoint: ContractEndpoint
) -> None:
    theirs = await contract_records(elsewhere, await elsewhere.person())
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", [*ON_RECORDS, ENDPOINTS[0]], ids=endpoint_id)
async def test_somebody_elses_contract_looks_missing(
    client: httpx.AsyncClient,
    contracting: Contracting,
    records: ContractRecords,
    endpoint: ContractEndpoint,
) -> None:
    person = await contracting.person()
    caller = contracting.caller(person, *_codes(endpoint), over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", CHANGES, ids=endpoint_id)
async def test_seeing_a_contract_is_not_enough_to_change_it(
    client: httpx.AsyncClient,
    contracting: Contracting,
    records: ContractRecords,
    endpoint: ContractEndpoint,
) -> None:
    person = await contracting.person()
    contracting.caller(person, VIEW)
    caller = contracting.caller(person, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")
