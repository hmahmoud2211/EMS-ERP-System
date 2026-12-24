"""What became of an order with what came for it and what was billed, and what still is to come
(D-170, D-171)."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from app.core.exceptions import FieldErrorCode
from app.modules.inventory.interface import NamedProduct, named_products
from app.modules.procurement.enums import INVOICE_PAYABLE, PurchaseOrderStatus
from app.modules.procurement.models import PurchaseOrder, PurchaseOrderLine, PurchaseRequestLine
from app.modules.procurement.repositories.invoices import billed_of
from app.modules.procurement.repositories.orders import lines_with_requested
from app.modules.procurement.services.comparison import line_amount
from app.modules.procurement.services.order_desk import OrderDesk

# Bought and never in stock (`inventory`).
SERVICE = "service"


@dataclass(frozen=True, slots=True)
class OrderedLine:
    line: PurchaseOrderLine
    requested: PurchaseRequestLine
    product: NamedProduct | None
    # By invoices that the organization owes.
    billed: Decimal

    @property
    def stocked_id(self) -> uuid.UUID | None:
        """The product, if it is kept in stock."""
        if self.product is None or self.product.kind == SERVICE:
            return None
        return self.product.id

    @property
    def left(self) -> Decimal:
        return self.line.quantity - self.line.received_quantity


async def ordered_lines(desk: OrderDesk, order: PurchaseOrder) -> dict[uuid.UUID, OrderedLine]:
    lines = await lines_with_requested(desk.session, desk.organization_id, order.id)
    products = await named_products(
        desk.session,
        desk.organization_id,
        {asked.product_id for _, asked in lines if asked.product_id},
    )
    billed = await billed_of(desk.session, desk.organization_id, order.id, INVOICE_PAYABLE)
    return {
        line.id: OrderedLine(
            line,
            asked,
            products.get(asked.product_id) if asked.product_id else None,
            billed.get(line.id, Decimal(0)),
        )
        for line, asked in lines
    }


def settle(order: PurchaseOrder, lines: Mapping[uuid.UUID, OrderedLine]) -> None:
    """After a receipt or a return: where the order stands, and what it still commits to. What was
    received drops out at exactly its price, and the delivery once all of it came. A closed order
    stays closed: what goes back then isn't expected again."""
    if order.status == PurchaseOrderStatus.CLOSED:
        return
    if all(each.left == 0 for each in lines.values()):
        order.status, order.committed_total = _all_came(lines), None
        return
    order.status = PurchaseOrderStatus.PARTIALLY_RECEIVED
    received = sum(
        (line_amount(each.line.received_quantity, each.line.unit_price) for each in lines.values()),
        Decimal(0),
    )
    order.committed_total = order.total - received


async def settle_bills(desk: OrderDesk, order: PurchaseOrder) -> None:
    """After an invoice, or a decision on one, was written to the database."""
    if order.status in {PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.BILLED}:
        order.status = _all_came(await ordered_lines(desk, order))


def _all_came(lines: Mapping[uuid.UUID, OrderedLine]) -> PurchaseOrderStatus:
    if all(each.billed >= each.line.quantity for each in lines.values()):
        return PurchaseOrderStatus.BILLED
    return PurchaseOrderStatus.RECEIVED


def stock_problems(
    stocked: bool, location_id: uuid.UUID | None, **labels: object
) -> list[tuple[str, FieldErrorCode]]:
    """A bin for what is kept in stock, and neither a bin nor a label for what isn't."""
    if stocked:
        return [("location_id", FieldErrorCode.REQUIRED)] if location_id is None else []
    given = {"location_id": location_id} | labels
    return [(name, FieldErrorCode.INVALID_CHOICE) for name, value in given.items() if value]
