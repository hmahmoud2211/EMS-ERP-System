"""Gathers what an invoice is compared with, and keeps what didn't match (D-171)."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Final

from app.modules.procurement.enums import INVOICE_STANDS, SupplierInvoiceStatus
from app.modules.procurement.models import (
    PurchaseOrder,
    PurchaseOrderLine,
    SupplierInvoice,
    SupplierInvoiceLine,
)
from app.modules.procurement.repositories.invoices import billed_of, delivery_billed
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.matching import (
    BilledCharge,
    BilledGoods,
    OrderFacts,
    Owed,
    Problem,
    match,
)
from app.modules.procurement.services.tolerances import tolerances_of
from app.shared.services.records import found

_NOTHING: Final = Decimal(0)


async def problems_of(
    desk: InvoiceDesk,
    invoice: SupplierInvoice,
    lines: Sequence[SupplierInvoiceLine],
    order: PurchaseOrder | None,
) -> list[Problem]:
    """With the order locked."""
    session, organization_id = desk.session, desk.organization_id
    facts = None
    if order is not None:
        billed = await billed_of(session, organization_id, order.id, INVOICE_STANDS, but=invoice.id)
        ordered = await desk.orders.lines.all(PurchaseOrderLine.purchase_order_id == order.id)
        facts = OrderFacts(
            {
                each.id: Owed(
                    each.unit_price, each.received_quantity, billed.get(each.id, _NOTHING)
                )
                for each in ordered
            },
            order.delivery_cost,
            await delivery_billed(session, organization_id, order.id, invoice.id),
        )
    goods, charges = [], []
    for line in lines:
        if line.charge_kind is not None:
            charges.append(BilledCharge(line.charge_kind, line.amount))
        elif None not in {line.purchase_order_line_id, line.quantity, line.unit_price}:
            goods.append(
                BilledGoods(
                    *(found(line.purchase_order_line_id), found(line.quantity)),
                    found(line.unit_price),
                )
            )
    return match(goods, charges, facts, await tolerances_of(session, organization_id))


def compared(invoice: SupplierInvoice, problems: Sequence[Problem]) -> None:
    status = SupplierInvoiceStatus.EXCEPTION if problems else SupplierInvoiceStatus.MATCHED
    invoice.status, invoice.problems = status, [each.kept() for each in problems]
