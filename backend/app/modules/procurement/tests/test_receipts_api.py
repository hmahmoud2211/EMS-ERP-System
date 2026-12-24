"""Goods receipts (D-170, BUSINESS_WORKFLOWS B7): partial deliveries, the stock that comes with them
at the order's price, and what the order still expects and commits to."""

import uuid
from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.modules.documents.tests.support import Library
from app.modules.finance.tests.support import Books
from app.modules.inventory.tests.stocked import assert_reconciled
from app.modules.procurement.models import GOODS_RECEIPT
from app.modules.procurement.permissions import RECEIPTS_CREATE, VIEW
from app.modules.procurement.tests.support import (
    ORDERS,
    RECEIPTS,
    RETURNS,
    START,
    Api,
    PurchasingOffice,
    made,
)
from app.modules.procurement.tests.yard import Yard
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

STOCK = "/api/v1/stock-operations"


async def test_a_lot_comes_with_its_day_and_goes_back_as_that_lot(
    api: Api, office: PurchasingOffice, manager: Caller
) -> None:
    lots_id = await office.product(tracking="lot")
    warehouse_id = await office.warehouse()
    bin_id = str(await office.location(warehouse_id))
    request_id = await office.request(manager.user_id, (9,), (lots_id,), status="approved")
    approver, viewer = await office.person(), await office.person()
    order_id = await office.order(
        *(request_id, await office.supplier(), manager.user_id, (9, "4")),
        status="sent",
        approved_by_id=approver.user_id,
        warehouse_id=warehouse_id,
    )
    [line_id] = await office.order_line_ids(order_id)
    line = {"order_line_id": str(line_id), "quantity": "4", "location_id": bin_id}
    values = {"purchase_order_id": str(order_id), "received_on": "2026-01-01"}
    unnamed = await api.record(RECEIPTS, **values, lines=[line])
    assert field_errors(unnamed) == {("lines.0.lot_number", "required")}
    lines = [line | {"lot_number": f"LOT-{each}", "expires_on": "2030-01-01"} for each in "AB"]
    receipt = made(await api.record(RECEIPTS, **values, lines=lines))
    assert [each["lot_number"] for each in receipt["lines"]] == ["LOT-A", "LOT-B"]
    back = {"receipt_line_id": receipt["lines"][1]["id"], "quantity": "3", "location_id": bin_id}
    returned = {"goods_receipt_id": receipt["id"], "returned_on": "2026-01-02"}
    made(await api.record(RETURNS, **returned, reason="wrong_item", lines=[back]))
    stock = Api(api.client, office.caller(viewer, "inventory.view"))
    items = made(await stock.get("/api/v1/stock", product_id=str(lots_id)))["items"]
    held = {each["lot"]["number"]: float(each["quantity"]) for each in items}
    assert held == {"LOT-A": 4, "LOT-B": 1}
    await assert_reconciled(office.session, office.organization_id)


async def test_a_part_comes_and_then_the_rest(yard: Yard) -> None:
    receipt = made(await yard.receive(yard.goods(0, "4")))
    assert receipt["number"].startswith("GRN-")
    assert receipt["warehouse"]["id"] == str(yard.warehouse_id)
    [line] = receipt["lines"]
    assert (float(line["quantity"]), float(line["unit_cost"])) == (4, 5)
    assert line["location"]["id"] == str(yard.bin_id)
    order = await yard.order()
    assert (order["status"], float(order["lines"][0]["received_quantity"])) == (
        *("partially_received",),
        4,
    )
    # 10 at 5, 2 at 100, and 20 for the delivery, less the 4 that came.
    assert float(order["committed"]["amount"]) == 250
    assert await yard.on_hand(yard.plain_id) == 4
    made(await yard.receive(yard.goods(0, "6"), yard.goods(1, "2", serial_numbers=["S-1", "S-2"])))
    order = await yard.order()
    assert (order["status"], order["committed"]) == ("received", None)
    assert await yard.on_hand(yard.plain_id) == 10
    assert await yard.on_hand(yard.numbered_id) == 2
    more = await yard.receive(yard.goods(0, "1"))
    assert error_code(more) == (409, "procurement.order_not_open")
    await assert_reconciled(yard.office.session, yard.office.organization_id)


async def test_its_stock_says_what_it_came_with(yard: Yard) -> None:
    receipt = made(await yard.receive(yard.goods(0, "4")))
    viewer = await yard.office.person()
    codes = ("inventory.view", "inventory.valuation.view")
    keeper = Api(yard.api.client, yard.office.caller(viewer, *codes))
    operation = made(await keeper.get(f"{STOCK}/{receipt['stock_operation_id']}"))
    assert operation["source"] == {"type": GOODS_RECEIPT, "id": receipt["id"]}
    [move] = operation["moves"]
    assert (move["kind"], float(move["unit_cost"]["amount"])) == ("receipt", 5)


async def test_never_more_than_is_expected(yard: Yard) -> None:
    """Two lines of one line of the order count together."""
    over = await yard.receive(yard.goods(0, "6"), yard.goods(0, "4.5"))
    assert error_code(over) == (409, "procurement.exceeds_order")
    [detail] = over.json()["error"]["details"]
    assert (detail["field"], float(detail["params"]["left"])) == ("lines.1.quantity", 4)
    assert await yard.on_hand(yard.plain_id) == 0
    made(await yard.receive(yard.goods(0, "6"), yard.goods(0, "4")))


async def test_what_is_wrong_is_told_at_its_line(yard: Yard) -> None:
    unknown = yard.goods(0, "1") | {"order_line_id": str(uuid.uuid7())}
    nowhere = yard.goods(0, "1") | {"location_id": None}
    refused = await yard.receive(unknown, nowhere)
    assert field_errors(refused) == {
        ("lines.0.order_line_id", "invalid_reference"),
        ("lines.1.location_id", "required"),
    }
    unnumbered = await yard.receive(yard.goods(0, "1"), yard.goods(1, "1"))
    assert field_errors(unnumbered) == {("lines.1.serial_numbers", "required")}
    elsewhere = str(await yard.office.location(await yard.office.warehouse()))
    strange = await yard.receive(yard.goods(0, "1") | {"location_id": elsewhere})
    assert field_errors(strange) == {("lines.0.location_id", "invalid_reference")}
    tomorrow = await yard.receive(yard.goods(0, "1"), received_on="2999-01-01")
    assert field_errors(tomorrow) == {("received_on", "out_of_range")}
    other = await yard.receive(yard.goods(0, "1"), purchase_order_id=str(uuid.uuid7()))
    assert field_errors(other) == {("purchase_order_id", "invalid_reference")}


async def test_nothing_comes_for_an_order_the_supplier_does_not_have(
    api: Api, office: PurchasingOffice, manager: Caller
) -> None:
    request_id = await office.request(manager.user_id, status="approved")
    supplier_id = await office.supplier()
    order_id = await office.order(request_id, supplier_id, manager.user_id, (1, "1"))
    [line_id] = await office.order_line_ids(order_id)
    line = {"order_line_id": str(line_id), "quantity": "1"}
    values = {"purchase_order_id": str(order_id), "received_on": "2026-01-01", "lines": [line]}
    refused = await api.record(RECEIPTS, **values)
    assert error_code(refused) == (409, "procurement.order_not_open")


async def test_what_is_not_kept_in_stock_needs_no_warehouse(
    api: Api, office: PurchasingOffice, manager: Caller
) -> None:
    """A service of the catalogue, and something that is only described."""
    service_id = await office.product(kind="service")
    request_id = await office.request(manager.user_id, (1, 2), (service_id,), status="approved")
    approver = await office.person()
    order_id = await office.order(
        *(request_id, await office.supplier(), manager.user_id, (1, "7"), (2, "3")),
        status="sent",
        approved_by_id=approver.user_id,
    )
    lines = [
        {"order_line_id": str(each), "quantity": quantity}
        for each, quantity in zip(await office.order_line_ids(order_id), ("1", "2"), strict=True)
    ]
    values: dict[str, Any] = {"purchase_order_id": str(order_id), "received_on": "2026-01-01"}
    binned = lines[0] | {"location_id": str(uuid.uuid7()), "lot_number": "L"}
    refused = await api.record(RECEIPTS, **values, lines=[binned])
    assert field_errors(refused) == {
        ("lines.0.location_id", "invalid_choice"),
        ("lines.0.lot_number", "invalid_choice"),
    }
    receipt = made(await api.record(RECEIPTS, **values, lines=lines))
    assert (receipt["warehouse"], receipt["stock_operation_id"]) == (None, None)
    assert made(await api.get(f"{ORDERS}/{order_id}"))["status"] == "received"


async def test_a_foreign_price_is_worth_that_days_rate(
    yard: Yard, office: PurchasingOffice
) -> None:
    await yard.in_currency("USD")
    unknown = await yard.receive(yard.goods(0, "1"))
    assert error_code(unknown) == (409, "procurement.rate_unknown")
    staff = office.staff
    books = Books(office.session, staff.records, office.grants, staff.factories)
    await books.rate("USD", "48.5", START)
    receipt = made(await yard.receive(yard.goods(0, "1")))
    assert Decimal(receipt["lines"][0]["unit_cost"]) == Decimal("242.5")


async def test_a_key_receives_once(yard: Yard) -> None:
    headers = yard.api.caller.headers | {"Idempotency-Key": str(uuid.uuid7())}
    body = yard.body(yard.goods(0, "4"))
    first = await yard.api.client.post(RECEIPTS, json=body, headers=headers)
    again = await yard.api.client.post(RECEIPTS, json=body, headers=headers)
    assert made(first)["id"] == made(again)["id"]
    assert await yard.on_hand(yard.plain_id) == 4
    keyless = await yard.api.post(RECEIPTS, **body)
    assert field_errors(keyless) == {("Idempotency-Key", "required")}


async def test_an_order_that_came_in_part_is_closed_and_not_cancelled(yard: Yard) -> None:
    made(await yard.receive(yard.goods(0, "4")))
    order = await yard.order()
    url = f"{ORDERS}/{order['id']}/actions"
    values = {"version": order["version"], "reason": "Synthetic"}
    for action in ("cancel", "revise"):
        refused = await yard.api.post(f"{url}/{action}", **values)
        assert error_code(refused) == (409, "invalid_state_transition")
    closed = made(await yard.api.post(f"{url}/close", **values))
    assert (closed["status"], closed["committed"], closed["close_reason"]) == (
        *("closed", None),
        "Synthetic",
    )
    late = await yard.receive(yard.goods(0, "1"))
    assert error_code(late) == (409, "procurement.order_not_open")
    # The 6 that never came may be ordered again, and no more.
    body = {
        "purchase_request_id": order["purchase_request"]["id"],
        "supplier_id": order["supplier"]["id"],
        "currency_code": "EGP",
    }
    line = {"request_line_id": order["lines"][0]["request_line_id"], "unit_price": "5"}
    over = await yard.api.post(ORDERS, **body, lines=[line | {"quantity": "7"}])
    assert error_code(over) == (409, "procurement.quantity_exceeded")
    made(await yard.api.post(ORDERS, **body, lines=[line | {"quantity": "6"}]))


async def test_a_branch_receives_in_its_own_warehouse(yard: Yard, office: PurchasingOffice) -> None:
    """Its keeper sees the order that is delivered there, though it is for a department of another
    branch, and none of its prices."""
    keeper = Api(
        yard.api.client,
        office.branch_caller(await office.person(), yard.branch_id, VIEW, RECEIPTS_CREATE),
    )
    assert await keeper.ids(ORDERS) == [str(yard.order_id)]
    elsewhere = await office.warehouse()
    there = yard.goods(0, "1") | {"location_id": str(await office.location(elsewhere))}
    refused = await keeper.record(RECEIPTS, **yard.body(there, warehouse_id=str(elsewhere)))
    assert field_errors(refused) == {("warehouse_id", "invalid_reference")}
    receipt = made(await keeper.record(RECEIPTS, **yard.body(yard.goods(0, "4"))))
    assert (receipt["lines"][0]["unit_cost"], receipt["can_view_prices"]) == (None, False)
    assert await keeper.ids(RECEIPTS) == [receipt["id"]]
    stranger = office.branch_caller(
        await office.person(), await office.branch(), VIEW, RECEIPTS_CREATE
    )
    other = Api(yard.api.client, stranger)
    assert await other.ids(RECEIPTS) == []
    assert error_code(await other.get(f"{RECEIPTS}/{receipt['id']}")) == (404, "not_found")
    hidden = await other.record(RECEIPTS, **yard.body(yard.goods(0, "1")))
    assert field_errors(hidden) == {("purchase_order_id", "invalid_reference")}


async def test_is_listed_searched_and_keeps_its_delivery_note(
    client: httpx.AsyncClient, yard: Yard, office: PurchasingOffice
) -> None:
    receipt = made(await yard.receive(yard.goods(0, "4"), delivery_note="SYN-DN-77"))
    assert await yard.api.ids(RECEIPTS, q="DN-77") == [receipt["id"]]
    assert await yard.api.ids(RECEIPTS, purchase_order_id=str(uuid.uuid7())) == []
    assert receipt["id"] in str(made(await yard.api.get("/api/v1/search", q="DN-77")))
    keeper = await office.person()
    caller = office.branch_caller(keeper, yard.branch_id, VIEW, RECEIPTS_CREATE, "documents.view")
    library = Library(office.session, office.staff, office.grants)
    document_id = str(await library.document(keeper, title="Synthetic delivery note"))
    record = {"record_type": GOODS_RECEIPT, "record_id": receipt["id"]}
    made(
        await Api(client, caller).post("/api/v1/document-links", **record, document_id=document_id)
    )


@pytest.mark.parametrize("quantity", ["0", "-1", "0.00001"])
async def test_a_quantity_is_a_real_one(yard: Yard, quantity: str) -> None:
    refused = await yard.receive(yard.goods(0, quantity))
    assert refused.status_code == 422
