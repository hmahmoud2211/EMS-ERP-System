"""Freight, customs, and other charges over the goods they were paid for (D-171): the stock is worth
that much more, as far as it is still there."""

import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.modules.finance.tests.support import Books
from app.modules.inventory.tests.stocked import assert_reconciled
from app.modules.procurement.models import PurchaseOrder
from app.modules.procurement.tests.support import (
    INVOICES,
    RECEIPTS,
    START,
    Api,
    PurchasingOffice,
    made,
)
from app.modules.procurement.tests.yard import Yard
from tests.support.api import error_code, field_errors

CUSTOMS = {"kind": "customs", "amount": "30", "description": "Synthetic duties"}


@pytest.fixture
async def came(yard: Yard) -> dict[str, Any]:
    """All of the order: 50 of the plain product, and 200 with serial numbers."""
    numbers = {"serial_numbers": ["S-1", "S-2"]}
    return made(await yard.receive(yard.goods(0, "10"), yard.goods(1, "2", **numbers)))


async def _customs(yard: Yard, by: Api, **values: Any) -> dict[str, Any]:
    """A broker's invoice, which somebody else accepted."""
    supplier_id = str(await yard.office.supplier())
    alone = {"purchase_order_id": None, "supplier_id": supplier_id, "charges": [CUSTOMS]}
    invoice = made(await yard.invoice(**(alone | values)))
    return made(await yard.act(invoice, "approve", by=by))


def _over(*receipts: dict[str, Any], basis: str = "value") -> dict[str, Any]:
    return {"goods_receipt_ids": [each["id"] for each in receipts], "basis": basis}


async def _reconciled(yard: Yard) -> None:
    await assert_reconciled(yard.office.session, yard.office.organization_id)


@pytest.mark.parametrize(("basis", "plain", "numbered"), [("value", 6, 24), ("quantity", 25, 5)])
async def test_goods_in_stock_take_their_share(
    yard: Yard, other: Api, came: dict[str, Any], basis: str, plain: int, numbered: int
) -> None:
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came, basis=basis)))
    landed = spread["landed_cost"]
    assert (landed["basis"], float(landed["total"]["amount"])) == (basis, 30)
    shares = {each["product"]["id"]: Decimal(each["amount"]) for each in landed["lines"]}
    assert shares == {str(yard.plain_id): plain, str(yard.numbered_id): numbered}
    assert all(each["amount"] == each["stock_value"] for each in landed["lines"])
    assert await yard.worth(yard.plain_id) == 50 + plain
    assert await yard.worth(yard.numbered_id) == 200 + numbered
    receipt = made(await yard.api.get(f"{RECEIPTS}/{came['id']}"))
    assert [Decimal(each["landed_cost"]) for each in receipt["lines"]] == [plain, numbered]
    # What the supplier was promised for them stays as it was.
    assert Decimal(receipt["lines"][0]["unit_cost"]) == 5
    await _reconciled(yard)


async def test_what_left_the_stock_takes_nothing_with_it(
    yard: Yard, other: Api, came: dict[str, Any]
) -> None:
    await yard.use(yard.plain_id, "4")
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    [plain, _] = spread["landed_cost"]["lines"]
    assert (float(plain["amount"]), float(plain["stock_value"])) == (6, 3.6)
    assert await yard.worth(yard.plain_id) == Decimal("33.6")
    # Three more leave with their part of it, and only the rest is taken back.
    await yard.use(yard.plain_id, "3")
    assert await yard.worth(yard.plain_id) == Decimal("16.8")
    undone = made(await yard.act(spread, "undo-spread"))
    assert undone["landed_cost"] is None
    assert await yard.worth(yard.plain_id) == 15
    assert await yard.worth(yard.numbered_id) == 200
    await _reconciled(yard)


async def test_when_all_of_it_left_the_stock_is_worth_nothing_still(
    yard: Yard, other: Api, came: dict[str, Any]
) -> None:
    await yard.use(yard.plain_id, "10")
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    assert await yard.worth(yard.plain_id) == 0
    made(await yard.act(spread, "undo-spread"))
    assert await yard.worth(yard.plain_id) == 0
    await _reconciled(yard)


async def test_is_spread_once_and_again_after_it_was_undone(
    yard: Yard, other: Api, came: dict[str, Any]
) -> None:
    invoice = await _customs(yard, other)
    assert error_code(await yard.act(invoice, "undo-spread")) == (
        *(409,),
        "procurement.charges_not_spread",
    )
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    twice = await yard.act(spread, "spread-charges", **_over(came))
    assert error_code(twice) == (409, "procurement.charges_spread")
    undone = made(await yard.act(spread, "undo-spread"))
    made(await yard.act(undone, "spread-charges", **_over(came, basis="quantity")))
    assert await yard.worth(yard.plain_id) == 75
    await _reconciled(yard)


async def test_cancelling_the_invoice_takes_its_charges_back(
    yard: Yard, other: Api, came: dict[str, Any]
) -> None:
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    cancelled = made(await yard.act(spread, "cancel", reason="Synthetic"))
    assert cancelled["landed_cost"] is None
    assert await yard.worth(yard.plain_id) == 50
    await _reconciled(yard)


async def test_what_went_back_carries_nothing(yard: Yard, other: Api, came: dict[str, Any]) -> None:
    line = {"receipt_line_id": came["lines"][0]["id"], "quantity": "10"}
    made(await yard.send_back(came["id"], line | {"location_id": str(yard.bin_id)}))
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    [only] = spread["landed_cost"]["lines"]
    assert (only["product"]["id"], float(only["amount"])) == (str(yard.numbered_id), 30)


async def test_delivery_that_the_order_agreed_on(yard: Yard, came: dict[str, Any]) -> None:
    """Of the order's own invoice, over the order's own receipts only."""
    delivery = {"kind": "delivery", "amount": "20"}
    invoice = made(await yard.invoice(yard.billed(0, "10", "5"), charges=[delivery]))
    assert invoice["status"] == "matched"
    office = yard.office
    maker, approver = await office.person(), await office.person()
    request_id = await office.request(maker.user_id, status="approved")
    order_id = await office.order(
        *(request_id, await office.supplier(), maker.user_id, (3, "1")),
        status="sent",
        approved_by_id=approver.user_id,
    )
    strange = {"id": str(await office.goods_receipt(order_id, maker.user_id))}
    refused = await yard.act(invoice, "spread-charges", **_over(came, strange))
    assert field_errors(refused) == {("goods_receipt_ids", "invalid_reference")}
    made(await yard.act(invoice, "spread-charges", **_over(came)))
    assert await yard.worth(yard.plain_id) == 54


async def test_several_orders_share_a_brokers_invoice(
    yard: Yard, other: Api, came: dict[str, Any]
) -> None:
    """One of them ordered what isn't kept in stock: its share is of no product."""
    office = yard.office
    maker, approver = await office.person(), await office.person()
    request_id = await office.request(maker.user_id, status="approved")
    order_id = await office.order(
        *(request_id, await office.supplier(), maker.user_id, (3, "250")),
        status="sent",
        approved_by_id=approver.user_id,
    )
    described = {"id": str(await office.goods_receipt(order_id, maker.user_id))}
    invoice = await _customs(yard, other)
    spread = made(await yard.act(invoice, "spread-charges", **_over(came, described)))
    values = {each["amount"]: each["stock_value"] for each in spread["landed_cost"]["lines"]}
    assert sorted((float(a), float(b)) for a, b in values.items()) == [
        *((3, 3), (12, 12), (15, 0)),
    ]
    await _reconciled(yard)


async def test_only_what_is_owed_is_spread(yard: Yard, came: dict[str, Any]) -> None:
    alone = {"purchase_order_id": None, "supplier_id": str(await yard.office.supplier())}
    waiting = made(await yard.invoice(**alone, charges=[CUSTOMS]))
    refused = await yard.act(waiting, "spread-charges", **_over(came))
    assert error_code(refused) == (409, "procurement.invoice_not_payable")
    goods = made(await yard.invoice(yard.billed(0, "10", "5")))
    refused = await yard.act(goods, "spread-charges", **_over(came))
    assert error_code(refused) == (409, "procurement.no_charges")
    nowhere = await yard.act(goods, "spread-charges", **_over({"id": str(uuid.uuid7())}))
    assert field_errors(nowhere) == {("goods_receipt_ids", "invalid_reference")}


async def test_a_foreign_charge_is_worth_its_days_rate(
    yard: Yard, other: Api, office: PurchasingOffice, came: dict[str, Any]
) -> None:
    invoice = await _customs(yard, other, currency_code="USD")
    unknown = await yard.act(invoice, "spread-charges", **_over(came))
    assert error_code(unknown) == (409, "procurement.rate_unknown")
    staff = office.staff
    books = Books(office.session, staff.records, office.grants, staff.factories)
    await books.rate("USD", "50", START + timedelta(days=2))
    spread = made(await yard.act(invoice, "spread-charges", **_over(came)))
    total = spread["landed_cost"]["total"]
    assert (float(total["amount"]), total["currency"]) == (1500, "EGP")
    assert await yard.worth(yard.plain_id) == 350


async def test_goods_for_nothing_have_no_value_to_spread_by(
    yard: Yard, other: Api, office: PurchasingOffice
) -> None:
    order = await office.reload(PurchaseOrder, yard.order_id)
    maker_id, approver_id = order.made_by_id, order.approved_by_id
    request_id = await office.request(maker_id, status="approved")
    order_id = await office.order(
        *(request_id, await office.supplier(), maker_id, (3, "0")),
        status="sent",
        approved_by_id=approver_id,
    )
    free = {"id": str(await office.goods_receipt(order_id, maker_id))}
    invoice = await _customs(yard, other)
    refused = await yard.act(invoice, "spread-charges", **_over(free))
    assert field_errors(refused) == {("basis", "incorrect")}
    made(await yard.act(invoice, "spread-charges", **_over(free, basis="quantity")))
    read = made(await yard.api.get(f"{INVOICES}/{invoice['id']}"))
    assert Decimal(read["landed_cost"]["lines"][0]["stock_value"]) == 0
