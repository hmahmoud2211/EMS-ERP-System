"""A warehouse that waits for a delivery: an order that its supplier has, for the tests of receipts,
inspections, returns, and the supplier's invoices (D-170, D-171). Everything is synthetic."""

import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import httpx

from app.modules.inventory.tests.stocked import worth_of
from app.modules.procurement.models import PurchaseOrder
from app.modules.procurement.tests.support import (
    INVOICES,
    ORDERS,
    RECEIPTS,
    RETURNS,
    Api,
    PurchasingOffice,
    made,
)


@dataclass(frozen=True)
class Yard:
    """Ten of a plain product at 5, and two with serial numbers at 100, with a delivery of 20."""

    api: Api
    # Of the stock too, for what is on hand.
    stock: Api
    office: PurchasingOffice
    order_id: uuid.UUID
    line_ids: list[uuid.UUID]
    plain_id: uuid.UUID
    numbered_id: uuid.UUID
    branch_id: uuid.UUID
    warehouse_id: uuid.UUID
    bin_id: uuid.UUID

    def goods(self, line: int, quantity: str, **values: Any) -> dict[str, Any]:
        named = {"order_line_id": str(self.line_ids[line]), "quantity": quantity}
        return named | {"location_id": str(self.bin_id)} | values

    def body(self, *lines: dict[str, Any], **values: Any) -> dict[str, Any]:
        body = {"purchase_order_id": str(self.order_id), "received_on": "2026-01-01"}
        return body | {"lines": list(lines)} | values

    async def receive(self, *lines: dict[str, Any], **values: Any) -> httpx.Response:
        return await self.api.record(RECEIPTS, **self.body(*lines, **values))

    async def inspect(
        self, receipt_id: str, *lines: dict[str, Any], **values: Any
    ) -> httpx.Response:
        body = {"inspected_on": "2026-01-02", "lines": list(lines)} | values
        return await self.api.record(f"{RECEIPTS}/{receipt_id}/inspections", **body)

    async def send_back(
        self, receipt_id: str, *lines: dict[str, Any], **values: Any
    ) -> httpx.Response:
        body = {"goods_receipt_id": receipt_id, "returned_on": "2026-01-02", "reason": "damaged"}
        return await self.api.record(RETURNS, **(body | {"lines": list(lines)} | values))

    def bill(self, *lines: dict[str, Any], **values: Any) -> dict[str, Any]:
        """What the supplier bills for the order, with a total that adds up."""
        charges = values.get("charges", [])
        worth = [Decimal(each["quantity"]) * Decimal(each["unit_price"]) for each in lines]
        worth += [Decimal(each["amount"]) for each in charges]
        body = {
            "supplier_invoice_no": "SYN-INV-1",
            "purchase_order_id": str(self.order_id),
            "invoice_date": "2026-01-03",
            "currency_code": "EGP",
            "lines": list(lines),
            "tax_total": "0",
        } | values
        return {"total": str(sum(worth, Decimal(body["tax_total"])))} | body

    def billed(self, line: int, quantity: str, unit_price: str) -> dict[str, Any]:
        named = {"order_line_id": str(self.line_ids[line])}
        return named | {"quantity": quantity, "unit_price": unit_price}

    async def invoice(self, *lines: dict[str, Any], **values: Any) -> httpx.Response:
        return await self.api.record(INVOICES, **self.bill(*lines, **values))

    async def act(
        self, invoice: dict[str, Any], action: str, *, by: Api | None = None, **values: Any
    ) -> httpx.Response:
        body = {"version": invoice["version"]} | values
        return await (by or self.api).post(f"{INVOICES}/{invoice['id']}/actions/{action}", **body)

    async def order(self) -> dict[str, Any]:
        return made(await self.api.get(f"{ORDERS}/{self.order_id}"))

    async def on_hand(self, product_id: uuid.UUID) -> float:
        stock = made(await self.stock.get(f"/api/v1/products/{product_id}/stock"))
        return float(stock["quantity"])

    async def worth(self, product_id: uuid.UUID) -> Decimal:
        """Of all that is on hand, in the base currency."""
        return await worth_of(self.office.session, product_id)

    async def use(self, product_id: uuid.UUID, quantity: str) -> None:
        person = await self.office.person()
        keeper = Api(self.api.client, self.office.caller(person, "inventory.moves.create"))
        line = {"product_id": str(product_id), "location_id": str(self.bin_id)}
        body = {"warehouse_id": str(self.warehouse_id), "lines": [line | {"quantity": quantity}]}
        made(await keeper.record("/api/v1/stock-issues", **body))

    async def in_currency(self, code: str) -> None:
        order = await self.office.reload(PurchaseOrder, self.order_id)
        order.currency_code = code
        await self.office.session.commit()


async def waiting_yard(api: Api, office: PurchasingOffice) -> Yard:
    branch_id = await office.branch()
    warehouse_id = await office.warehouse(branch_id=branch_id)
    plain_id = await office.product()
    numbered_id = await office.product(tracking="serial")
    buyer, approver, viewer = [await office.person() for _ in range(3)]
    request_id = await office.request(
        buyer.user_id, (10, 2), (plain_id, numbered_id), status="approved"
    )
    order_id = await office.order(
        *(request_id, await office.approved_supplier(), buyer.user_id, (10, "5"), (2, "100")),
        status="sent",
        approved_by_id=approver.user_id,
        warehouse_id=warehouse_id,
        delivery_cost=20,
    )
    return Yard(
        api=api,
        stock=Api(api.client, office.caller(viewer, "inventory.view")),
        office=office,
        order_id=order_id,
        line_ids=await office.order_line_ids(order_id),
        plain_id=plain_id,
        numbered_id=numbered_id,
        branch_id=branch_id,
        warehouse_id=warehouse_id,
        bin_id=await office.location(warehouse_id),
    )
