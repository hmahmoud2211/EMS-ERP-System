"""Builds the read models of suppliers' invoices, with a fixed number of queries per page
(D-171)."""

import uuid
from collections.abc import Collection

from app.modules.inventory.interface import NamedProduct, named_units
from app.modules.organizations.interface import Organization
from app.modules.procurement.enums import SupplierInvoiceStatus
from app.modules.procurement.models import (
    GoodsReceiptLine,
    LandedCost,
    LandedCostLine,
    SupplierInvoice,
)
from app.modules.procurement.schemas.invoices import (
    InvoicedChargeRead,
    InvoicedGoodsRead,
    InvoiceProblem,
    LandedCostLineRead,
    LandedCostRead,
    SupplierInvoiceListItem,
    SupplierInvoiceRead,
)
from app.modules.procurement.schemas.receipts import ReceivedOrder, ReturnedReceipt
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.received import OrderedLine, ordered_lines
from app.modules.users.interface import user_summaries
from app.shared.schemas.money import Money


async def invoice_items(
    desk: InvoiceDesk, invoices: Collection[SupplierInvoice]
) -> list[SupplierInvoiceListItem]:
    suppliers = await desk.orders.sourcing.suppliers.among({each.supplier_id for each in invoices})
    orders = await desk.orders.orders.among(
        {each.purchase_order_id for each in invoices if each.purchase_order_id}
    )
    return [
        SupplierInvoiceListItem(
            id=each.id,
            number=each.number,
            supplier_invoice_no=each.supplier_invoice_no,
            supplier=SupplierSummary.model_validate(suppliers[each.supplier_id]),
            purchase_order=ReceivedOrder.model_validate(orders[each.purchase_order_id])
            if each.purchase_order_id
            else None,
            invoice_date=each.invoice_date,
            due_date=each.due_date,
            total=Money(amount=each.total, currency=each.currency_code),
            status=SupplierInvoiceStatus(each.status),
            version=each.version,
            created_at=each.created_at,
            updated_at=each.updated_at,
        )
        for each in invoices
    ]


async def invoice_read(desk: InvoiceDesk, invoice: SupplierInvoice) -> SupplierInvoiceRead:
    """With its lines, what didn't match, and what the caller may do with it."""
    [item] = await invoice_items(desk, [invoice])
    people = await user_summaries(
        desk.session, {each for each in (invoice.entered_by_id, invoice.decided_by_id) if each}
    )
    lines = await desk.lines_of(invoice.id)
    ordered = await _ordered(
        desk, {invoice.purchase_order_id} if invoice.purchase_order_id else set()
    )
    units = await named_units(
        desk.session, desk.organization_id, {each.requested.unit_id for each in ordered.values()}
    )
    landed = await desk.landed_cost_of(invoice.id)
    can_decide = invoice.status == SupplierInvoiceStatus.EXCEPTION and await desk.may_decide(
        invoice
    )
    return SupplierInvoiceRead(
        **dict(item),
        lines=[
            InvoicedGoodsRead.model_validate(
                {
                    "id": line.id,
                    "order_line_id": line.purchase_order_line_id,
                    "product": (of_order := ordered[line.purchase_order_line_id]).product,
                    "description": of_order.requested.description,
                    "unit": units[of_order.requested.unit_id],
                    "quantity": line.quantity,
                    "unit_price": line.unit_price,
                    "amount": line.amount,
                    "ordered_unit_price": of_order.line.unit_price,
                    "received_quantity": of_order.line.received_quantity,
                }
            )
            for line in lines
            if line.purchase_order_line_id is not None
        ],
        charges=[
            InvoicedChargeRead.model_validate(
                {
                    "id": line.id,
                    "kind": line.charge_kind,
                    "description": line.description,
                    "amount": line.amount,
                }
            )
            for line in lines
            if line.charge_kind is not None
        ],
        lines_total=invoice.lines_total,
        tax_total=invoice.tax_total,
        rounding=invoice.rounding,
        problems=[InvoiceProblem.model_validate(each) for each in invoice.problems],
        landed_cost=await _landed(desk, landed) if landed else None,
        note=invoice.note,
        entered_by=people.get(invoice.entered_by_id),
        decided_by=people.get(invoice.decided_by_id) if invoice.decided_by_id else None,
        decided_at=invoice.decided_at,
        decision_note=invoice.decision_note,
        cancelled_at=invoice.cancelled_at,
        cancel_reason=invoice.cancel_reason,
        can_manage=await desk.may_manage(),
        can_decide=can_decide,
    )


async def _ordered(
    desk: InvoiceDesk, order_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, OrderedLine]:
    orders = await desk.orders.orders.among(order_ids)
    lines: dict[uuid.UUID, OrderedLine] = {}
    for order in orders.values():
        lines |= await ordered_lines(desk.orders, order)
    return lines


async def _landed(desk: InvoiceDesk, landed: LandedCost) -> LandedCostRead:
    organization = await desk.session.get_one(Organization, desk.organization_id)
    lines = await desk.landed_lines.all(
        LandedCostLine.landed_cost_id == landed.id, order_by=(LandedCostLine.id,)
    )
    came = {
        each.id: each
        for each in await desk.receipts.lines.all(
            GoodsReceiptLine.id.in_({line.goods_receipt_line_id for line in lines})
        )
    }
    receipts = await desk.receipts.receipts.among({each.goods_receipt_id for each in came.values()})
    ordered = await _ordered(desk, {each.purchase_order_id for each in receipts.values()})
    people = await user_summaries(desk.session, {landed.spread_by_id})

    def product(line: LandedCostLine) -> NamedProduct | None:
        return ordered[came[line.goods_receipt_line_id].purchase_order_line_id].product

    return LandedCostRead.model_validate(
        {
            "id": landed.id,
            "basis": landed.basis,
            "exchange_rate": landed.exchange_rate,
            "total": Money(amount=landed.amount, currency=organization.base_currency_code),
            "spread_by": people.get(landed.spread_by_id),
            "created_at": landed.created_at,
            "lines": [
                LandedCostLineRead(
                    receipt_line_id=line.goods_receipt_line_id,
                    goods_receipt=ReturnedReceipt.model_validate(
                        receipts[came[line.goods_receipt_line_id].goods_receipt_id]
                    ),
                    product=product(line),
                    amount=line.amount,
                    stock_value=line.stock_value,
                )
                for line in lines
            ],
        }
    )
