"""Landed costs (D-171): the charges of an invoice, such as freight and customs, spread over the
goods that they were paid for. What is still in stock is worth that much more."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.finance.interface import rates_to_base
from app.modules.inventory.interface import AddedCost, Source, StockCosts
from app.modules.procurement.enums import INVOICE_PAYABLE, SpreadBasis
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    LANDED_COST,
    GoodsReceiptLine,
    LandedCost,
    LandedCostLine,
    PurchaseOrder,
    SupplierInvoice,
)
from app.modules.procurement.schemas.invoices import ChargesSpread
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.matching import shares
from app.modules.procurement.services.received import ordered_lines
from app.shared.repositories.reference import get_currency
from app.shared.services.records import found
from app.shared.services.rounding import rounded


@dataclass(frozen=True, slots=True)
class _Carrier:
    line: GoodsReceiptLine
    # Null for what isn't kept in stock.
    product_id: uuid.UUID | None

    @property
    def quantity(self) -> Decimal:
        return self.line.quantity - self.line.returned_quantity

    def weight(self, basis: SpreadBasis) -> Decimal:
        if basis is SpreadBasis.QUANTITY:
            return self.quantity
        return self.quantity * self.line.unit_cost


async def spread(
    desk: InvoiceDesk, invoice_id: uuid.UUID, payload: ChargesSpread
) -> SupplierInvoice:
    seen = found(await desk.invoices.get(invoice_id))
    carriers = await _carriers(desk, seen, {*payload.goods_receipt_ids})
    invoice = await desk.locked(invoice_id, payload.version)
    if invoice.status not in INVOICE_PAYABLE:
        raise procurement_error(ProcurementError.INVOICE_NOT_PAYABLE)
    if await desk.landed_cost_of(invoice_id) is not None:
        raise procurement_error(ProcurementError.CHARGES_SPREAD)
    charges = [each.amount for each in await desk.lines_of(invoice_id) if each.charge_kind]
    rate, units = await _rate(desk, invoice)
    total = rounded(sum(charges, Decimal(0)) * rate, units)
    if not total:
        raise procurement_error(ProcurementError.NO_CHARGES)
    weights = [each.weight(payload.basis) for each in carriers]
    if not any(weights):
        # All of it went back, or it cost nothing.
        raise invalid("basis" if carriers else "goods_receipt_ids", FieldErrorCode.INCORRECT)
    landed = LandedCost(
        id=uuid.uuid7(),
        organization_id=desk.organization_id,
        supplier_invoice_id=invoice_id,
        basis=payload.basis,
        exchange_rate=rate,
        amount=total,
        spread_by_id=desk.user_id,
    )
    desk.session.add(landed)
    await desk.session.flush()
    amounts = shares(total, weights, units)
    costs = [
        (index, AddedCost(each.product_id, each.quantity, amounts[index]))
        for index, each in enumerate(carriers)
        if each.product_id is not None and amounts[index]
    ]
    stock = StockCosts(desk.session, desk.organization_id)
    worth = await stock.add([cost for _, cost in costs], Source(LANDED_COST, landed.id))
    values = {index: value for (index, _), value in zip(costs, worth, strict=True)}
    desk.session.add_all(
        LandedCostLine(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            landed_cost_id=landed.id,
            goods_receipt_line_id=each.line.id,
            amount=amounts[index],
            stock_value=values.get(index, Decimal(0)),
        )
        for index, each in enumerate(carriers)
    )
    invoice.updated_at = datetime.now(UTC)
    return await desk.committed(invoice)


async def undo_spread(desk: InvoiceDesk, invoice_id: uuid.UUID, version: int) -> SupplierInvoice:
    invoice, _ = await desk.to_change(invoice_id, version)
    landed = await desk.landed_cost_of(invoice_id)
    if landed is None:
        raise procurement_error(ProcurementError.CHARGES_NOT_SPREAD)
    await undo(desk, landed)
    invoice.updated_at = datetime.now(UTC)
    return await desk.committed(invoice)


async def undo(desk: InvoiceDesk, landed: LandedCost) -> None:
    """In the caller's transaction, with the invoice locked."""
    landed.undone_at, landed.undone_by_id = datetime.now(UTC), desk.user_id
    stock = StockCosts(desk.session, desk.organization_id)
    await stock.take_back(Source(LANDED_COST, landed.id))


async def _carriers(
    desk: InvoiceDesk, invoice: SupplierInvoice, receipt_ids: Collection[uuid.UUID]
) -> list[_Carrier]:
    """What came with the receipts and didn't go back, their orders locked so that none goes back
    meanwhile."""
    receipts = await desk.receipts.receipts.among(receipt_ids)
    for receipt_id in receipt_ids:
        receipt = receipts.get(receipt_id)
        if receipt is None or invoice.purchase_order_id not in {None, receipt.purchase_order_id}:
            raise invalid("goods_receipt_ids")
    order_ids = {each.purchase_order_id for each in receipts.values()}
    if invoice.purchase_order_id is not None:
        order_ids.add(invoice.purchase_order_id)
    # In one order, by the purchase request that is locked first: two of these never wait for
    # each other.
    of_requests = (
        select(PurchaseOrder.id)
        .where(
            PurchaseOrder.organization_id == desk.organization_id, PurchaseOrder.id.in_(order_ids)
        )
        .order_by(PurchaseOrder.purchase_request_id, PurchaseOrder.id)
    )
    products: dict[uuid.UUID, uuid.UUID | None] = {}
    for order_id in list((await desk.session.execute(of_requests)).scalars()):
        order = await desk.orders.to_change(order_id)
        ordered = await ordered_lines(desk.orders, order)
        products |= {line_id: each.stocked_id for line_id, each in ordered.items()}
    lines = await desk.receipts.lines.all(
        GoodsReceiptLine.goods_receipt_id.in_(receipts),
        order_by=(GoodsReceiptLine.goods_receipt_id, GoodsReceiptLine.position),
    )
    carriers = [_Carrier(line, products[line.purchase_order_line_id]) for line in lines]
    return [each for each in carriers if each.quantity > 0]


async def _rate(desk: InvoiceDesk, invoice: SupplierInvoice) -> tuple[Decimal, int]:
    """Of the invoice's day, with the base currency's minor units. None is guessed."""
    code = invoice.currency_code
    known = await rates_to_base(desk.session, desk.organization_id, {code}, invoice.invoice_date)
    if code not in known.rates:
        detail = field_detail("invoice_date", FieldErrorCode.INCORRECT, {"currency": code})
        raise procurement_error(ProcurementError.RATE_UNKNOWN, detail)
    base = found(await get_currency(desk.session, known.base_currency))
    return known.rates[code], base.minor_units
