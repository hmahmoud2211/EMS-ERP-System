"""Receipts, issues, transfers, and returns (D-162)."""

import uuid
from typing import Any

import pytest

from app.modules.inventory.tests.floor import Floor, done
from app.modules.inventory.tests.support import ISSUES, MOVES, RECEIPTS, RETURNS, SERIALS
from tests.support.api import error_code, field_errors

NO_STOCK = (409, "insufficient_stock")


async def test_the_average_follows_receipts_and_issues_take_it(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    first = done(await floor.receive(product_id, "10", unit_cost="10"))
    assert first["value"] == {"amount": "100.0000", "currency": "EGP"}
    done(await floor.receive(product_id, "30", unit_cost="20"))
    assert await floor.average(product_id) == "17.5000"
    issued = done(await floor.issue(product_id, "4"))
    assert (issued["unit_cost"]["amount"], issued["value"]["amount"]) == ("17.5000", "70.0000")
    # A receipt that states no cost comes in at the average, and leaves it as it is.
    assert done(await floor.receive(product_id, "2"))["value"]["amount"] == "35.0000"
    assert await floor.average(product_id) == "17.5000"
    assert await floor.held(product_id) == {floor.here: "38.0000"}
    await floor.reconciled()


async def test_the_first_receipt_states_a_cost(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    response = await floor.receive(product_id, "1")
    assert error_code(response) == (409, "inventory.cost_unknown")
    assert field_errors(response) == {("lines.0.unit_cost", "required")}
    done(await floor.receive(product_id, "1", unit_cost="0"))  # Free is a cost.


async def test_nothing_goes_below_zero(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    assert error_code(await floor.issue(product_id, "1")) == NO_STOCK
    done(await floor.receive(product_id, "3", unit_cost="1"))
    response = await floor.issue(product_id, "4")
    assert error_code(response) == NO_STOCK
    [detail] = response.json()["error"]["details"]
    assert detail["field"] == "lines.0.quantity"
    assert detail["params"] == {"available": "3.0000"}
    # In the other bin there is none.
    assert error_code(await floor.issue(product_id, "1", location_id=str(floor.there))) == NO_STOCK
    # Two lines together take more than there is: neither is recorded.
    line = floor.line(product_id, "2")
    assert error_code(await floor.post(ISSUES, floor.body(line, line))) == NO_STOCK
    assert await floor.held(product_id) == {floor.here: "3.0000"}


async def test_a_transfer_moves_stock_and_no_value(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "10", unit_cost="3"))
    done(await floor.transfer(product_id, "4"))
    assert await floor.held(product_id) == {floor.here: "6.0000", floor.there: "4.0000"}
    assert await floor.average(product_id) == "3.0000"
    response = await floor.transfer(product_id, "1", to_location_id=str(floor.here))
    assert field_errors(response) == {("lines.0.to_location_id", "invalid_choice")}
    await floor.reconciled()


async def test_a_return_comes_back_at_what_it_was_issued_for(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "3", unit_cost="33.3333"))
    issued = done(await floor.issue(product_id, "3"))
    done(await floor.receive(product_id, "1", unit_cost="500"))
    values = [done(await floor.give_back(issued["id"], "1"))["value"]["amount"] for _ in range(3)]
    assert values == ["33.3300", "33.3400", "33.3300"]  # Together the 100 that went out.
    response = await floor.give_back(issued["id"], "1")
    assert error_code(response) == (409, "inventory.return_exceeds_issue")
    await floor.reconciled()


async def test_only_an_issue_is_returned_and_no_more_than_it_took(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    received = done(await floor.receive(product_id, "5", unit_cost="1"))
    response = await floor.give_back(received["id"], "1")
    assert field_errors(response) == {("lines.0.move_id", "invalid_reference")}
    issued = done(await floor.issue(product_id, "2"))
    line = {"move_id": issued["id"], "quantity": "1.5", "location_id": str(floor.here)}
    # The unit is whole pieces.
    response = await floor.post(RETURNS, floor.body(line))
    assert field_errors(response) == {("lines.0.quantity", "invalid_format")}
    twice = line | {"quantity": "2"}
    response = await floor.post(RETURNS, floor.body(twice, twice))
    assert error_code(response) == (409, "inventory.return_exceeds_issue")
    assert response.json()["error"]["details"][0]["params"] == {"available": "0.0000"}


async def test_a_serial_number_is_one_item_for_its_whole_life(floor: Floor) -> None:
    product_id = await floor.stockroom.product(tracking="serial")
    number = {"serial_numbers": ["SYN-1"]}
    done(await floor.receive(product_id, "1", unit_cost="7", **number))
    again = await floor.receive(product_id, "1", unit_cost="7", **number)
    assert error_code(again) == (409, "inventory.serial_known")

    async def seen() -> dict[str, Any]:
        params = {"product_id": str(product_id)}
        url, headers = SERIALS, floor.caller.headers
        [item] = (await floor.client.get(url, params=params, headers=headers)).json()["items"]
        serial: dict[str, Any] = item
        return serial

    done(await floor.transfer(product_id, "1", **number))
    # And back, to a bin that it left before.
    back = {"from_location_id": str(floor.there), "to_location_id": str(floor.here)}
    done(await floor.transfer(product_id, "1", **number, **back))
    assert (await seen())["location"]["id"] == str(floor.here)
    issued = done(await floor.issue(product_id, "1", **number))
    serial = await seen()
    assert (serial["status"], serial["location"]) == ("issued", None)
    assert error_code(await floor.issue(product_id, "1", **number)) == NO_STOCK
    assert error_code(await floor.receive(product_id, "1", **number)) == (
        409,
        "inventory.serial_known",
    )
    done(await floor.give_back(issued["id"], "1"))
    assert (await seen())["status"] == "in_stock"
    done(await floor.issue(product_id, "1", **number))
    response = await floor.give_back(issued["id"], "1")  # The first issue: that one is over.
    assert error_code(response) == (409, "inventory.return_exceeds_issue")
    params = {"serial_id": serial["id"]}
    trace = await floor.client.get(MOVES, params=params, headers=floor.caller.headers)
    kinds = [item["kind"] for item in trace.json()["items"]]
    assert sorted(kinds) == ["issue", "issue", "receipt", "return", "transfer", "transfer"]
    await floor.reconciled()


async def test_lots_are_kept_apart(floor: Floor) -> None:
    product_id = await floor.stockroom.product(tracking="lot")
    first = {"lot_number": "SYN-L1", "expires_on": "2027-06-30"}
    done(await floor.receive(product_id, "5", unit_cost="1", **first))
    done(await floor.receive(product_id, "5", unit_cost="1", lot_number="SYN-L2"))
    assert error_code(await floor.issue(product_id, "6", lot_number="SYN-L1")) == NO_STOCK
    assert error_code(await floor.issue(product_id, "1", lot_number="SYN-L3")) == NO_STOCK
    moved = done(await floor.issue(product_id, "5", lot_number="SYN-L1"))
    assert moved["lot"]["expires_on"] == "2027-06-30"
    another_day = first | {"expires_on": "2027-07-31"}
    response = await floor.receive(product_id, "1", **another_day)
    assert error_code(response) == (409, "inventory.lot_expiry_differs")
    await floor.reconciled()


@pytest.mark.parametrize(
    ("tracking", "values", "error"),
    [
        ("lot", {}, ("lines.0.lot_number", "required")),
        ("none", {"lot_number": "L"}, ("lines.0.lot_number", "invalid_choice")),
        ("none", {"expires_on": "2027-01-01"}, ("lines.0.expires_on", "invalid_choice")),
        ("none", {"serial_numbers": ["1", "2"]}, ("lines.0.serial_numbers", "invalid_choice")),
        ("serial", {}, ("lines.0.serial_numbers", "required")),
        ("serial", {"serial_numbers": ["1"]}, ("lines.0.serial_numbers", "required")),
        ("serial", {"serial_numbers": ["1", "1"]}, ("lines.0.serial_numbers", "required")),
        ("none", {"quantity": "1.5"}, ("lines.0.quantity", "invalid_format")),
        ("none", {"quantity": "0"}, ("lines.0.quantity", "out_of_range")),
    ],
)
async def test_a_line_fits_its_product(
    floor: Floor, tracking: str, values: dict[str, Any], error: tuple[str, str]
) -> None:
    product_id = await floor.stockroom.product(tracking=tracking)
    line = floor.line(product_id, "2", unit_cost="1") | values
    response = await floor.post(RECEIPTS, floor.body(line))
    assert response.status_code == 422, response.text
    assert field_errors(response) == {error}


async def test_what_a_line_names_can_be_used(floor: Floor) -> None:
    stockroom = floor.stockroom
    service = await stockroom.product(kind="service")
    idle = await stockroom.product(status="inactive")
    known = await stockroom.product()
    closed = await stockroom.location(floor.warehouse_id, status="inactive")
    elsewhere = await stockroom.location(await stockroom.warehouse())
    lines = [
        floor.line(service, "1", unit_cost="1"),
        floor.line(idle, "1", unit_cost="1"),
        floor.line(uuid.uuid7(), "1", unit_cost="1"),
        floor.line(known, "1", unit_cost="1", location_id=str(closed)),
        floor.line(known, "1", unit_cost="1", location_id=str(elsewhere)),
    ]
    response = await floor.post(RECEIPTS, floor.body(*lines))
    assert field_errors(response) == {
        ("lines.0.product_id", "invalid_choice"),
        ("lines.1.product_id", "inactive_reference"),
        ("lines.2.product_id", "invalid_reference"),
        ("lines.3.location_id", "inactive_reference"),
        ("lines.4.location_id", "invalid_reference"),
    }


async def test_what_is_left_of_a_product_out_of_use_can_go_out(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "2", unit_cost="1"))
    url = f"/api/v1/products/{product_id}/actions/deactivate"
    response = await floor.client.post(url, json={"version": 1}, headers=floor.caller.headers)
    assert response.status_code == 200, response.text
    done(await floor.issue(product_id, "2"))


async def test_a_request_sent_twice_moves_stock_once(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    body = floor.body(floor.line(product_id, "5", unit_cost="1"))
    keyless = await floor.client.post(RECEIPTS, json=body, headers=floor.caller.headers)
    assert field_errors(keyless) == {("Idempotency-Key", "required")}
    headers = floor.caller.headers | {"Idempotency-Key": str(uuid.uuid7())}
    first = await floor.client.post(RECEIPTS, json=body, headers=headers)
    second = await floor.client.post(RECEIPTS, json=body, headers=headers)
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    assert await floor.held(product_id) == {floor.here: "5.0000"}


async def test_totals_that_do_not_fit_are_refused(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    response = await floor.receive(product_id, "1000000000", unit_cost="1000000000000")
    assert field_errors(response) == {("lines.0.quantity", "out_of_range")}
