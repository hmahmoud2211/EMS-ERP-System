"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.integrations.object_storage import ObjectStorage
from app.modules.procurement.permissions import VIEW
from app.modules.procurement.routers import ROUTERS
from app.modules.procurement.tests.endpoints import (
    ENDPOINTS,
    IMPORT_FILE_ID,
    INVOICE_ENDPOINTS,
    NEEDS_AN_APPROVAL,
    ORDER_ENDPOINTS,
    OWN_ONLY,
    RFQ_ENDPOINTS,
    SUPPLIER_ENDPOINTS,
    SUPPLIER_IMPORTS,
    ProcurementEndpoint,
    ProcurementRecords,
    placeholder_records,
    procurement_records,
)
from app.modules.procurement.tests.support import (
    ALL_PERMISSIONS,
    MODULES,
    SUPPLIERS,
    PurchasingOffice,
)
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send
from tests.support.http import module_client
from tests.support.imports import as_csv, upload_csv

ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
ORGANIZATION_WIDE = (*RFQ_ENDPOINTS, *ORDER_ENDPOINTS, *INVOICE_ENDPOINTS)
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def records(office: PurchasingOffice) -> ProcurementRecords:
    return await procurement_records(office)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 93


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: ProcurementEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: ProcurementEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_is_enough(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    storage: ObjectStorage,
    office: PurchasingOffice,
    records: ProcurementRecords,
    endpoint: ProcurementEndpoint,
) -> None:
    # A member reads a request or an order with a view of it, or as its approver.
    code = VIEW if endpoint.permission == MEMBER else endpoint.permission
    caller = office.caller(await office.person(), code)
    if endpoint.path.startswith(SUPPLIER_IMPORTS):
        content = as_csv({"supplier_ref": "S1", "name_en": "Synthetic import"})
        purpose = "procurement.import"
        await upload_csv(db_session, storage, caller, content, purpose, id=IMPORT_FILE_ID)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path in NEEDS_AN_APPROVAL:
        assert error_code(response) == (409, "invalid_state_transition")
    elif endpoint.path in OWN_ONLY:
        assert error_code(response) == (403, "procurement.not_own_request")
    else:
        assert response.status_code in {200, 201, 204}, response.text


@pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    records: ProcurementRecords,
    endpoint: ProcurementEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = office.caller(await office.person(), *others)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: PurchasingOffice,
    records: ProcurementRecords,
    endpoint: ProcurementEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: PurchasingOffice,
    endpoint: ProcurementEndpoint,
) -> None:
    theirs = await procurement_records(elsewhere)
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", SUPPLIER_ENDPOINTS, ids=endpoint_id)
async def test_a_narrow_grant_reads_suppliers_and_nothing_else(
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    records: ProcurementRecords,
    endpoint: ProcurementEndpoint,
) -> None:
    person = await office.person()
    caller = office.caller(person, endpoint.permission, scope=DataScope.BRANCH)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission == VIEW:
        assert response.status_code == 200, response.text
    else:
        assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize(
    "endpoint",
    [each for each in ORGANIZATION_WIDE if each.permission not in {VIEW, MEMBER}],
    ids=endpoint_id,
)
async def test_a_narrow_grant_asks_for_no_quotation_orders_nothing_and_reads_no_price(
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    records: ProcurementRecords,
    endpoint: ProcurementEndpoint,
) -> None:
    caller = office.caller(await office.person(), endpoint.permission, scope=DataScope.BRANCH)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


async def test_the_module_is_off_until_its_phase_is_signed_off(
    settings: Settings, office: PurchasingOffice, grants: GrantTable
) -> None:
    caller = office.caller(await office.person(), VIEW)
    async with module_client(settings, office.session, grants, *MODULES) as client:
        response = await client.get(SUPPLIERS, headers=caller.headers)
    assert error_code(response) == (403, "module_disabled")
