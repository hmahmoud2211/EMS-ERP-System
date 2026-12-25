"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Reading units of measure needs membership alone (D-172).
"""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.integrations.object_storage import ObjectStorage
from app.modules.inventory.models import ProductCategory, UnitOfMeasure
from app.modules.inventory.permissions import PRODUCTS_MANAGE, VIEW
from app.modules.inventory.routers import ROUTERS
from app.modules.inventory.tests.endpoints import (
    ENDPOINTS,
    IMPORT_FILE_ID,
    OWN_ONLY,
    PRODUCT_IMPORTS,
    InventoryEndpoint,
    InventoryRecords,
    inventory_records,
    placeholder_records,
)
from app.modules.inventory.tests.support import (
    ALL_PERMISSIONS,
    BY_BARCODE,
    MODULES,
    PRODUCTS,
    UNITS,
    Stockroom,
)
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send
from tests.support.http import module_client
from tests.support.imports import as_csv, upload_csv

ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
# What belongs to a warehouse. How much of a product there is, is told of the reached ones only.
STOCK_RECORDS = {
    *("warehouse", "location", "operation", "serial"),
    *("reservation", "adjustment", "exception", "count", "rule"),
}
PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def records(stockroom: Stockroom) -> InventoryRecords:
    return await inventory_records(stockroom)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 87


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: InventoryEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: InventoryEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_is_enough(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    storage: ObjectStorage,
    stockroom: Stockroom,
    records: InventoryRecords,
    endpoint: InventoryEndpoint,
) -> None:
    caller = stockroom.caller(await stockroom.person(), endpoint.permission)
    if endpoint.path.startswith(PRODUCT_IMPORTS):
        category = await stockroom.reload(ProductCategory, records.category_id)
        unit = await stockroom.reload(UnitOfMeasure, records.unit_id)
        row = {"kind": "equipment", "category": category.code, "unit": unit.code}
        content = as_csv(row | {"name_en": "Synthetic import"})
        purpose = "inventory.import"
        await upload_csv(db_session, storage, caller, content, purpose, id=IMPORT_FILE_ID)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path in OWN_ONLY:
        assert error_code(response) == (403, "inventory.not_own_request")
    else:
        assert response.status_code in {200, 201, 204}, response.text


@pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    stockroom: Stockroom,
    records: InventoryRecords,
    endpoint: InventoryEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = stockroom.caller(await stockroom.person(), *others)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: Stockroom,
    records: InventoryRecords,
    endpoint: InventoryEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Stockroom, endpoint: InventoryEndpoint
) -> None:
    response = await send(client, endpoint, manager.headers, await inventory_records(elsewhere))
    assert error_code(response) == (404, "not_found")


async def test_another_organizations_barcode_is_not_found(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Stockroom
) -> None:
    await elsewhere.product(barcode="SYN-THEIRS")
    response = await client.get(BY_BARCODE, params={"code": "SYN-THEIRS"}, headers=manager.headers)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
async def test_a_narrow_grant_reads_the_whole_catalogue_and_no_stock(
    client: httpx.AsyncClient,
    stockroom: Stockroom,
    records: InventoryRecords,
    endpoint: InventoryEndpoint,
) -> None:
    person = await stockroom.person()
    caller = stockroom.caller(person, endpoint.permission, scope=DataScope.BRANCH)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.permission == PRODUCTS_MANAGE:
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.method == "GET" and endpoint.resource not in STOCK_RECORDS:
        assert response.status_code == 200, response.text
    elif endpoint.kind == "record":
        assert error_code(response) == (404, "not_found")
    elif endpoint.method == "GET":
        assert response.json()["items"] == []
    else:
        # A branch, a warehouse, or an issue that the grant doesn't reach.
        assert error_code(response) == (422, "validation_error")


async def test_a_member_without_the_catalogue_reads_the_units_alone(
    client: httpx.AsyncClient, stockroom: Stockroom, records: InventoryRecords
) -> None:
    caller = stockroom.caller(await stockroom.person())
    units = await client.get(UNITS, headers=caller.headers)
    assert units.status_code == 200, units.text
    assert units.json()["items"]
    denied = await client.get(PRODUCTS, headers=caller.headers)
    assert error_code(denied) == (403, "permission_denied")


async def test_the_module_is_off_until_its_phase_is_signed_off(
    settings: Settings, stockroom: Stockroom, grants: GrantTable
) -> None:
    caller = stockroom.caller(await stockroom.person(), VIEW)
    async with module_client(settings, stockroom.session, grants, *MODULES) as client:
        response = await client.get(PRODUCTS, headers=caller.headers)
    assert error_code(response) == (403, "module_disabled")
