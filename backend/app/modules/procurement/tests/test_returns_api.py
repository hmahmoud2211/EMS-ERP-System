"""Inspections and purchase returns (D-170, BUSINESS_WORKFLOWS B8): what is rejected or sent back
leaves the stock, and the order expects it again."""

import uuid

from app.modules.inventory.tests.stocked import assert_reconciled
from app.modules.procurement.permissions import INSPECTIONS_RECORD, RECEIPTS_CREATE, VIEW
from app.modules.procurement.tests.support import ORDERS, RECEIPTS, RETURNS, Api, made
from app.modules.procurement.tests.yard import Yard
from tests.support.api import error_code, field_errors

SERIALS = ["S-1", "S-2"]


async def test_what_an_inspection_rejects_goes_back(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "10")))
    line = {"receipt_line_id": came["lines"][0]["id"], "finding": "Dented"}
    line |= {"accepted_quantity": "7", "rejected_quantity": "2", "location_id": str(yard.bin_id)}
    receipt = made(await yard.inspect(came["id"], line))
    [read] = receipt["lines"]
    totals = [float(read[f"{name}_quantity"]) for name in ("accepted", "rejected", "returned")]
    assert totals == [7, 2, 2]
    [inspection] = receipt["inspections"]
    assert inspection["lines"][0]["finding"] == "Dented"
    back = made(await yard.api.get(f"{RETURNS}/{inspection['purchase_return_id']}"))
    assert (back["reason"], back["quality_inspection_id"]) == ("rejected", inspection["id"])
    assert float(back["lines"][0]["quantity"]) == 2
    assert await yard.on_hand(yard.plain_id) == 8
    order = await yard.order()
    assert (order["status"], float(order["lines"][0]["received_quantity"])) == (
        "partially_received",
        8,
    )
    # 2 at 5 are expected again, with the 2 at 100 and the delivery.
    assert float(order["committed"]["amount"]) == 230
    # One is left to inspect.
    over = await yard.inspect(came["id"], line | {"accepted_quantity": "0"})
    assert error_code(over) == (409, "procurement.exceeds_receipt")
    accepted = {"receipt_line_id": line["receipt_line_id"], "accepted_quantity": "1"}
    made(await yard.inspect(came["id"], accepted | {"rejected_quantity": "0"}))
    # The replacement.
    made(await yard.receive(yard.goods(0, "2")))
    assert await yard.on_hand(yard.plain_id) == 10
    await assert_reconciled(yard.office.session, yard.office.organization_id)


async def test_an_inspection_says_what_it_found(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "4")))
    line = {"receipt_line_id": came["lines"][0]["id"]}
    nothing = await yard.inspect(
        came["id"], line | {"accepted_quantity": "0", "rejected_quantity": "0"}
    )
    assert field_errors(nothing) == {("lines.0.accepted_quantity", "required")}
    unsaid = await yard.inspect(
        came["id"], line | {"accepted_quantity": "0", "rejected_quantity": "1"}
    )
    assert field_errors(unsaid) == {("lines.0.finding", "required")}
    whole = line | {"accepted_quantity": "1", "rejected_quantity": "0"}
    twice = await yard.inspect(came["id"], whole, whole)
    assert field_errors(twice) == {("lines.1.receipt_line_id", "not_unique")}
    early = await yard.inspect(came["id"], whole, inspected_on="2025-12-31")
    assert field_errors(early) == {("inspected_on", "out_of_range")}


async def test_a_numbered_item_goes_back_and_comes_again(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(1, "2", serial_numbers=SERIALS)))
    line = {"receipt_line_id": came["lines"][0]["id"], "quantity": "1"}
    line |= {"location_id": str(yard.bin_id)}
    strange = await yard.send_back(came["id"], line | {"serial_numbers": ["S-9"]})
    assert field_errors(strange) == {("lines.0.serial_numbers", "invalid_reference")}
    back = made(await yard.send_back(came["id"], line | {"serial_numbers": ["S-1"]}))
    assert back["number"].startswith("PRT-")
    assert await yard.on_hand(yard.numbered_id) == 1
    gone = await yard.send_back(came["id"], line | {"serial_numbers": ["S-1"]})
    assert error_code(gone) == (409, "insufficient_stock")
    # Repaired, it is received again.
    made(await yard.receive(yard.goods(1, "1", serial_numbers=["S-1"])))
    assert await yard.on_hand(yard.numbered_id) == 2
    await assert_reconciled(yard.office.session, yard.office.organization_id)


async def test_no_more_goes_back_than_came_or_is_there(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "4")))
    line = {"receipt_line_id": came["lines"][0]["id"], "location_id": str(yard.bin_id)}
    over = await yard.send_back(came["id"], line | {"quantity": "5"})
    assert error_code(over) == (409, "procurement.exceeds_receipt")
    elsewhere = str(await yard.office.location(yard.warehouse_id))
    moved = await yard.send_back(came["id"], line | {"quantity": "1", "location_id": elsewhere})
    assert error_code(moved) == (409, "insufficient_stock")
    chosen = await yard.send_back(came["id"], line | {"quantity": "1"}, reason="rejected")
    assert field_errors(chosen) == {("reason", "invalid_choice")}
    early = await yard.send_back(came["id"], line | {"quantity": "1"}, returned_on="2025-12-31")
    assert field_errors(early) == {("returned_on", "out_of_range")}
    unknown = await yard.send_back(str(uuid.uuid7()), line | {"quantity": "1"})
    assert field_errors(unknown) == {("goods_receipt_id", "invalid_reference")}
    made(await yard.send_back(came["id"], line | {"quantity": "4"}, reason="correction"))
    order = await yard.order()
    assert (order["status"], order["committed"]) == ("partially_received", order["total"])


async def test_a_closed_order_expects_nothing_again(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "4")))
    order = await yard.order()
    url = f"{ORDERS}/{order['id']}/actions/close"
    made(await yard.api.post(url, version=order["version"], reason="x"))
    line = {"receipt_line_id": came["lines"][0]["id"], "location_id": str(yard.bin_id)}
    made(await yard.send_back(came["id"], line | {"quantity": "1"}))
    order = await yard.order()
    assert (order["status"], order["committed"]) == ("closed", None)
    assert float(order["lines"][0]["received_quantity"]) == 3


async def test_a_grant_reaches_what_came_to_its_warehouses(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "4")))
    line = {"receipt_line_id": came["lines"][0]["id"]}
    seen = line | {"accepted_quantity": "1", "rejected_quantity": "0"}
    office, client = yard.office, yard.api.client
    url = f"{RECEIPTS}/{came['id']}/inspections"
    body = {"inspected_on": "2026-01-02", "lines": [seen]}
    here, there = yard.branch_id, await office.branch()
    codes = (VIEW, INSPECTIONS_RECORD, RECEIPTS_CREATE)
    stranger = Api(client, office.branch_caller(await office.person(), there, *codes))
    assert error_code(await stranger.record(url, **body)) == (404, "not_found")
    keeper = Api(client, office.branch_caller(await office.person(), here, *codes))
    made(await keeper.record(url, **body))
    back = line | {"quantity": "1", "location_id": str(yard.bin_id)}
    values = {"goods_receipt_id": came["id"], "returned_on": "2026-01-02", "reason": "damaged"}
    refused = await stranger.record(RETURNS, **values, lines=[back])
    assert field_errors(refused) == {("goods_receipt_id", "invalid_reference")}
    record = made(await keeper.record(RETURNS, **values, lines=[back]))
    assert await keeper.ids(RETURNS) == [record["id"]]
    assert await stranger.ids(RETURNS) == []
    assert error_code(await stranger.get(f"{RETURNS}/{record['id']}")) == (404, "not_found")


async def test_only_what_came_back_is_received_again(yard: Yard) -> None:
    """What went back to a supplier can't come back into stock as if an issue had taken it."""
    came = made(await yard.receive(yard.goods(0, "4")))
    line = {"receipt_line_id": came["lines"][0]["id"], "location_id": str(yard.bin_id)}
    back = made(await yard.send_back(came["id"], line | {"quantity": "1"}))
    codes = ("inventory.view", "inventory.moves.create")
    keeper = Api(yard.api.client, yard.office.caller(await yard.office.person(), *codes))
    operation = made(await keeper.get(f"/api/v1/stock-operations/{back['stock_operation_id']}"))
    [move] = operation["moves"]
    assert (operation["kind"], move["kind"]) == ("supplier_return", "supplier_return")
    returned = {"move_id": move["id"], "quantity": "1", "location_id": str(yard.bin_id)}
    refused = await keeper.record(
        "/api/v1/stock-returns", warehouse_id=str(yard.warehouse_id), lines=[returned]
    )
    assert field_errors(refused) == {("lines.0.move_id", "invalid_reference")}
