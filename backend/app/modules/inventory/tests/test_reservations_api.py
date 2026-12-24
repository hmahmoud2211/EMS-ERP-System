"""Stock kept for something, and stock that can't be used (D-163)."""

import uuid

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import Caller as AnyCaller
from app.modules.inventory.tests.floor import Floor, done, made
from app.modules.inventory.tests.support import MODULES, RESERVATIONS, switched_on
from app.shared.registries import ModuleRegistry
from app.shared.services.record_sources import StockSource
from tests.support.access import GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

NO_STOCK = (409, "insufficient_stock")


async def test_nothing_else_takes_what_is_reserved(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    kept = made(await floor.reserve(product_id, "3"))
    assert (kept["quantity"], kept["issued_quantity"], kept["status"]) == (
        "3.0000",
        "0.0000",
        "active",
    )
    stock = await floor.stock_of(product_id)
    assert (stock["quantity"], stock["reserved_quantity"]) == ("5.0000", "3.0000")
    assert stock["available_quantity"] == "2.0000"
    response = await floor.issue(product_id, "3")
    assert error_code(response) == NO_STOCK
    assert response.json()["error"]["details"][0]["params"] == {"available": "2.0000"}
    assert error_code(await floor.transfer(product_id, "3")) == NO_STOCK
    assert error_code(await floor.reserve(product_id, "3")) == NO_STOCK
    done(await floor.issue(product_id, "2"))
    await floor.reconciled()


async def test_an_issue_takes_what_was_kept_for_it(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    kept = made(await floor.reserve(product_id, "5"))
    named = {"reservation_id": kept["id"]}
    assert done(await floor.issue(product_id, "2", **named))["reservation_id"] == kept["id"]
    response = await floor.issue(product_id, "4", **named)
    assert field_errors(response) == {("lines.0.reservation_id", "invalid_reference")}
    await floor.reconciled()
    done(await floor.issue(product_id, "3", **named))
    url = f"{RESERVATIONS}/{kept['id']}"
    after = (await floor.client.get(url, headers=floor.caller.headers)).json()
    assert (after["status"], after["issued_quantity"]) == ("consumed", "5.0000")
    assert error_code(await floor.act(url, "release")) == (409, "invalid_state_transition")
    await floor.reconciled()


async def test_a_reservation_covers_its_own_place_only(floor: Floor) -> None:
    product_id, other_id = await floor.stockroom.product(), await floor.stockroom.product()
    for each in (product_id, other_id):
        done(await floor.receive(each, "2", unit_cost="1"))
        done(await floor.receive(each, "2", location_id=str(floor.there)))
    kept = made(await floor.reserve(product_id, "1"))
    for each, place in ((other_id, floor.here), (product_id, floor.there)):
        response = await floor.issue(each, "1", location_id=str(place), reservation_id=kept["id"])
        assert field_errors(response) == {("lines.0.reservation_id", "invalid_reference")}
    unknown = await floor.issue(product_id, "1", reservation_id=str(uuid.uuid7()))
    assert field_errors(unknown) == {("lines.0.reservation_id", "invalid_reference")}


async def test_what_is_released_is_free_again(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "4", unit_cost="1"))
    kept = made(await floor.reserve(product_id, "4"))
    done(await floor.issue(product_id, "1", reservation_id=kept["id"]))
    released = made(await floor.act(f"{RESERVATIONS}/{kept['id']}", "release"))
    assert (released["status"], released["issued_quantity"]) == ("released", "1.0000")
    done(await floor.issue(product_id, "3"))
    await floor.reconciled()


async def test_one_numbered_item_is_reserved(floor: Floor) -> None:
    product_id = await floor.stockroom.product(tracking="serial")
    numbers = ["SYN-1", "SYN-2"]
    received = await floor.receive(product_id, "2", serial_numbers=numbers, unit_cost="1")
    assert received.status_code == 201
    kept = made(await floor.reserve(product_id, "1", serial_number="SYN-1"))
    assert kept["serial"]["number"] == "SYN-1"
    assert error_code(await floor.issue(product_id, "1", serial_numbers=["SYN-1"])) == NO_STOCK
    done(await floor.issue(product_id, "1", serial_numbers=["SYN-2"]))
    without_number = await floor.reserve(product_id, "1")
    assert field_errors(without_number) == {("serial_number", "required")}
    await floor.reconciled()


async def test_it_is_kept_for_something(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "1", unit_cost="1"))
    assert field_errors(await floor.reserve(product_id, "1", note=None)) == {("note", "required")}
    source = {"type": "synthetic.job", "id": str(uuid.uuid7())}
    response = await floor.reserve(product_id, "1", source=source)
    assert field_errors(response) == {("source", "invalid_reference")}


async def test_a_record_of_another_module_is_named_where_its_module_lets_the_caller(
    floor: Floor, settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> None:
    job_id = uuid.uuid7()

    async def uses(_: AsyncSession, __: AnyCaller, record_id: uuid.UUID) -> bool:
        return record_id == job_id

    def extend(registry: ModuleRegistry) -> None:
        switched_on(registry)
        registry.stock_sources.add_sources("inventory", StockSource("inventory.job", uses))

    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "2", unit_cost="1"))
    async with module_client(settings, db_session, grants, *MODULES, extend=extend) as client:
        floor.client = client
        named = {"type": "inventory.job", "id": str(job_id)}
        kept = made(await floor.reserve(product_id, "1", source=named, note=None))
        assert kept["source"] == named
        query: dict[str, str] = {"source_type": "inventory.job", "source_id": str(job_id)}
        found = await client.get(RESERVATIONS, params=query, headers=floor.caller.headers)
        assert [item["id"] for item in found.json()["items"]] == [kept["id"]]
        theirs = named | {"id": str(uuid.uuid7())}
        response: httpx.Response = await floor.reserve(product_id, "1", source=theirs)
        assert field_errors(response) == {("source", "invalid_reference")}


async def test_damaged_stock_is_neither_issued_nor_reserved(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    damaged = str(await floor.stockroom.location(floor.warehouse_id, holds_damaged=True))
    done(await floor.receive(product_id, "5", unit_cost="1"))
    done(await floor.transfer(product_id, "2", to_location_id=damaged))
    stock = await floor.stock_of(product_id)
    assert (stock["damaged_quantity"], stock["available_quantity"]) == ("2.0000", "3.0000")
    response = await floor.issue(product_id, "1", location_id=damaged)
    assert field_errors(response) == {("lines.0.location_id", "invalid_choice")}
    response = await floor.reserve(product_id, "1", location_id=damaged)
    assert field_errors(response) == {("location_id", "invalid_choice")}
    # Repaired, it goes back.
    back = {"from_location_id": damaged, "to_location_id": str(floor.here)}
    done(await floor.transfer(product_id, "1", **back))
    await floor.reconciled()
