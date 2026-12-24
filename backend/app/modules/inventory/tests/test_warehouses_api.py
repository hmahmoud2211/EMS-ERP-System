"""Warehouses, their bins, and whose they are (D-162)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.inventory.permissions import (
    MOVES_CREATE,
    VALUATION_VIEW,
    VIEW,
    WAREHOUSES_MANAGE,
)
from app.modules.inventory.tests.floor import Floor, done
from app.modules.inventory.tests.support import (
    LOCATIONS,
    LOTS,
    MOVES,
    OPERATIONS,
    PRODUCTS,
    RECEIPTS,
    SERIALS,
    STOCK,
    TRANSFERS,
    WAREHOUSES,
    Stockroom,
    listed,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

BRANCHES = "/api/v1/branches"


async def act(floor: Floor, url: str, action: str, version: int = 1) -> httpx.Response:
    url = f"{url}/actions/{action}"
    return await floor.client.post(url, json={"version": version}, headers=floor.caller.headers)


async def test_a_new_warehouse_has_a_bin(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    branch_id = await stockroom.branch()
    body = {"code": "wh-1", "name_en": "Synthetic", "branch_id": str(branch_id)}
    response = await client.post(WAREHOUSES, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    warehouse = response.json()
    assert (warehouse["code"], warehouse["branch"]["id"]) == ("WH-1", str(branch_id))
    params = {"warehouse_id": warehouse["id"]}
    bins = (await client.get(LOCATIONS, params=params, headers=manager.headers)).json()["items"]
    assert [each["code"] for each in bins] == ["MAIN"]
    again = await client.post(WAREHOUSES, json=body, headers=manager.headers)
    assert field_errors(again) == {("code", "not_unique")}
    # Set up by mistake: it goes with its bin.
    url = f"{WAREHOUSES}/{warehouse['id']}"
    assert (await client.delete(url, headers=manager.headers)).status_code == 204
    assert await listed(client, manager, LOCATIONS) == []


async def test_a_bin_has_its_code_once_in_its_warehouse(floor: Floor) -> None:
    other = await floor.stockroom.warehouse()
    for warehouse_id, status in (
        (floor.warehouse_id, 201),
        (floor.warehouse_id, 409),
        (other, 201),
    ):
        body = {"warehouse_id": str(warehouse_id), "code": "A-01"}
        response = await floor.client.post(LOCATIONS, json=body, headers=floor.caller.headers)
        assert response.status_code == status, response.text


async def test_nothing_with_stock_goes_out_of_use(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "1", unit_cost="1"))
    places = (f"{LOCATIONS}/{floor.here}", f"{WAREHOUSES}/{floor.warehouse_id}")
    for url in places:
        assert error_code(await act(floor, url, "deactivate")) == (409, "inventory.holds_stock")
    assert (await act(floor, f"{LOCATIONS}/{floor.there}", "deactivate")).status_code == 200
    done(await floor.issue(product_id, "1"))
    for url in places:
        assert (await act(floor, url, "deactivate")).status_code == 200
        # Its history stays.
        response = await floor.client.delete(url, headers=floor.caller.headers)
        assert error_code(response) == (409, "record_in_use")
    response = await floor.receive(product_id, "1")
    assert field_errors(response) == {("warehouse_id", "inactive_reference")}


async def test_a_branch_is_used_while_its_warehouse_is(floor: Floor) -> None:
    stockroom = floor.stockroom
    branch_id = await stockroom.branch()
    warehouse_id = await stockroom.warehouse(branch_id=branch_id)
    person = await stockroom.person()
    caller = stockroom.caller(person, "organizations.branches.manage", WAREHOUSES_MANAGE)
    branch, warehouse = f"{BRANCHES}/{branch_id}", f"{WAREHOUSES}/{warehouse_id}"

    async def go(url: str, action: str, version: int) -> httpx.Response:
        url = f"{url}/actions/{action}"
        return await floor.client.post(url, json={"version": version}, headers=caller.headers)

    blocked = await go(branch, "deactivate", 1)
    assert error_code(blocked) == (409, "organizations.active_dependents"), blocked.text
    assert (await go(warehouse, "deactivate", 1)).status_code == 200
    assert (await go(branch, "deactivate", 1)).status_code == 200
    assert error_code(await go(warehouse, "activate", 2)) == (409, "inventory.branch_inactive")
    body = {"code": "SYN-W", "name_en": "S", "branch_id": str(branch_id)}
    response = await floor.client.post(WAREHOUSES, json=body, headers=caller.headers)
    assert field_errors(response) == {("branch_id", "inactive_reference")}


async def test_a_product_that_moved_keeps_its_unit_and_tracking(floor: Floor) -> None:
    product_id, unit_id = await floor.stockroom.product(), await floor.stockroom.unit()
    done(await floor.receive(product_id, "1", unit_cost="1"))
    done(await floor.issue(product_id, "1"))
    changes: tuple[dict[str, Any], ...] = (
        {"unit_id": str(unit_id)},
        {"tracking": "lot"},
        {"kind": "service"},
    )
    url, headers = f"{PRODUCTS}/{product_id}", floor.caller.headers
    for change in changes:
        response = await floor.client.patch(url, json=change | {"version": 1}, headers=headers)
        assert error_code(response) == (409, "inventory.product_has_moved"), change
    kept = {"version": 1, "kind": "consumable", "tracking": "none", "name_en": "Synthetic, renamed"}
    assert (await floor.client.patch(url, json=kept, headers=headers)).status_code == 200
    assert error_code(await floor.client.delete(url, headers=headers)) == (409, "record_in_use")


@pytest.fixture
async def keeper(floor: Floor) -> tuple[Caller, uuid.UUID, uuid.UUID]:
    """Who keeps another branch's warehouse, that warehouse, and its bin."""
    stockroom = floor.stockroom
    branch_id = await stockroom.branch()
    warehouse_id = await stockroom.warehouse(branch_id=branch_id)
    codes = (VIEW, WAREHOUSES_MANAGE, MOVES_CREATE)
    caller = stockroom.branch_caller(await stockroom.person(), branch_id, *codes)
    return caller, warehouse_id, await stockroom.location(warehouse_id)


async def test_a_branch_grant_keeps_to_its_branch(
    floor: Floor, keeper: tuple[Caller, uuid.UUID, uuid.UUID]
) -> None:
    caller, warehouse_id, bin_id = keeper
    client, product_id = floor.client, await floor.stockroom.product(tracking="serial")
    done(await floor.receive(product_id, "1", unit_cost="1", serial_numbers=["SYN-1"]))
    lot_id = await floor.stockroom.product(tracking="lot")
    done(await floor.receive(lot_id, "1", unit_cost="1", lot_number="SYN-L"))
    assert await listed(client, caller, WAREHOUSES) == [warehouse_id]
    assert await listed(client, caller, LOCATIONS) == [bin_id]
    for url in (STOCK, MOVES, OPERATIONS, LOTS, SERIALS):
        assert await listed(client, caller, url) == [], url
    # Neither of the two ways between the warehouses is theirs to take.
    line = {"product_id": str(product_id), "quantity": "1", "serial_numbers": ["SYN-1"]}
    line |= {"from_location_id": str(floor.here), "to_location_id": str(bin_id)}
    body = floor.body(line, to_warehouse_id=str(warehouse_id))
    response = await floor.post(TRANSFERS, body, caller)
    assert field_errors(response) == {("warehouse_id", "invalid_reference")}
    branch_id = floor.stockroom.staff.records.branch_id
    warehouse = {"code": "SYN-W", "name_en": "S", "branch_id": str(branch_id)}
    response = await client.post(WAREHOUSES, json=warehouse, headers=caller.headers)
    assert field_errors(response) == {("branch_id", "invalid_reference")}
    # Once it arrives, they see where it came from, and nothing else of the other warehouse.
    done(await floor.post(TRANSFERS, body))
    assert len(await listed(client, caller, STOCK)) == 1
    assert len(await listed(client, caller, SERIALS)) == 1
    [move] = (await client.get(MOVES, headers=caller.headers)).json()["items"]
    assert move["from_location"]["id"] == str(floor.here)
    response = await client.get(f"{PRODUCTS}/{product_id}/stock", headers=caller.headers)
    assert response.json()["quantity"] == "1.0000"
    response = await client.get(f"{PRODUCTS}/{lot_id}/stock", headers=caller.headers)
    assert response.json()["quantity"] == "0"


async def test_costs_need_their_permission(
    floor: Floor, keeper: tuple[Caller, uuid.UUID, uuid.UUID]
) -> None:
    caller, warehouse_id, bin_id = keeper
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "1", unit_cost="12"))
    line = floor.line(product_id, "1", location_id=str(bin_id))
    body = {"warehouse_id": str(warehouse_id), "lines": [line | {"unit_cost": "1"}]}
    assert error_code(await floor.post(RECEIPTS, body, caller)) == (403, "permission_denied")
    response = await floor.post(RECEIPTS, body | {"lines": [line]}, caller)
    move = done(response)
    assert not {"unit_cost", "value"} & set(move)
    operation = f"{OPERATIONS}/{response.json()['id']}"
    stock = f"{PRODUCTS}/{product_id}/stock"
    for url in (operation, stock, MOVES, STOCK):
        text = (await floor.client.get(url, headers=caller.headers)).text
        assert "cost" not in text, url
        assert "value" not in text, url
    # With it over their branch, they see what the branch's stock cost.
    stockroom = floor.stockroom
    branch_id = (
        await floor.client.get(f"{WAREHOUSES}/{warehouse_id}", headers=caller.headers)
    ).json()["branch"]["id"]
    person = await stockroom.person()
    codes = (VIEW, MOVES_CREATE, VALUATION_VIEW)
    head = stockroom.branch_caller(person, uuid.UUID(branch_id), *codes)
    [seen] = (await floor.client.get(operation, headers=head.headers)).json()["moves"]
    assert seen["unit_cost"] == {"amount": "12.0000", "currency": "EGP"}
    done(await floor.post(RECEIPTS, body, head))
