"""Entering suppliers' invoices, and comparing them with the order and what came (D-171,
BUSINESS_WORKFLOWS B9). One that matches may be paid at once. Any other is an exception, which
somebody who had no part in it decides on (`invoice_decisions`)."""

import uuid
from collections.abc import Collection
from datetime import timedelta
from decimal import Decimal
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.procurement.enums import (
    ORDER_WITH_SUPPLIER,
    SupplierInvoiceStatus,
)
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    PurchaseOrder,
    PurchaseOrderLine,
    SupplierInvoice,
    SupplierInvoiceLine,
)
from app.modules.procurement.schemas.invoices import SupplierInvoiceCreate
from app.modules.procurement.schemas.requests import MAX_TOTAL
from app.modules.procurement.services.comparing import compared, problems_of
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.numbers import next_invoice_number
from app.modules.procurement.services.receipt_desk import check_day
from app.modules.procurement.services.received import settle_bills
from app.shared.repositories.reference import get_currency
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import guarded_write
from app.shared.services.records import ReferenceCheck, found
from app.shared.services.rounding import rounded

_NOTHING: Final = Decimal(0)
CONSTRAINTS: Final = {"uq_supplier_invoices_supplier_number": "supplier_invoice_no"}


class SupplierInvoicing:
    def __init__(self, desk: InvoiceDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: SupplierInvoiceCreate) -> SupplierInvoice:
        desk = self.desk
        check_day("invoice_date", payload.invoice_date)
        if not any(sign.isalnum() for sign in payload.supplier_invoice_no.replace("ـ", "")):
            # Nothing to tell it from another one by.
            raise invalid("supplier_invoice_no", FieldErrorCode.INCORRECT)
        order = await self._order(payload)
        invoice = SupplierInvoice(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            supplier_id=order.supplier_id if order else await self._supplier(payload),
            **payload.model_dump(
                include={"supplier_invoice_no", "purchase_order_id", "invoice_date", "due_date"}
            ),
            **payload.model_dump(include={"currency_code", "tax_total", "total", "note"}),
            entered_by_id=desk.user_id,
        )
        lines = await self._lines(invoice, payload, order)
        if invoice.due_date is None and order is not None and order.payment_terms_days is not None:
            invoice.due_date = invoice.invoice_date + timedelta(days=order.payment_terms_days)
        elif invoice.due_date is not None and invoice.due_date < invoice.invoice_date:
            raise invalid("due_date", FieldErrorCode.OUT_OF_RANGE)
        compared(invoice, await problems_of(desk, invoice, lines, order))
        # Last, since everybody who enters an invoice in the organization waits for it.
        invoice.number = await next_invoice_number(self.session, desk.organization_id)
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(invoice)
        self.session.add_all(lines)
        await self.session.flush()
        if order is not None:
            await settle_bills(desk.orders, order)
        return await desk.committed(invoice)

    async def match_again(self, invoice_id: uuid.UUID, version: int) -> SupplierInvoice:
        invoice, order = await self.desk.to_change(invoice_id, version)
        if invoice.status != SupplierInvoiceStatus.EXCEPTION:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        lines = await self.desk.lines_of(invoice_id)
        compared(invoice, await problems_of(self.desk, invoice, lines, order))
        await self.session.flush()
        if order is not None:
            await settle_bills(self.desk.orders, order)
        return await self.desk.committed(invoice)

    async def _order(self, payload: SupplierInvoiceCreate) -> PurchaseOrder | None:
        """Locked. Its supplier and its currency are the invoice's."""
        if payload.purchase_order_id is None:
            return None
        orders = self.desk.orders
        if await orders.orders.get(payload.purchase_order_id) is None:
            raise invalid("purchase_order_id")
        order = await orders.to_change(payload.purchase_order_id)
        if order.status not in ORDER_WITH_SUPPLIER:
            raise procurement_error(ProcurementError.ORDER_NOT_SENT)
        if payload.supplier_id not in {None, order.supplier_id}:
            raise invalid("supplier_id", FieldErrorCode.INCORRECT)
        if payload.currency_code != order.currency_code:
            raise invalid("currency_code", FieldErrorCode.INCORRECT)
        return order

    async def _supplier(self, payload: SupplierInvoiceCreate) -> uuid.UUID:
        if payload.supplier_id is None:
            raise invalid("supplier_id", FieldErrorCode.REQUIRED)
        await check_currency(self.session, payload.currency_code)
        suppliers = self.desk.orders.sourcing.suppliers
        references = ReferenceCheck()
        named = await suppliers.among({payload.supplier_id}, share=True)
        references.check("supplier_id", named.get(payload.supplier_id))
        references.raise_if_any()
        return payload.supplier_id

    async def _lines(
        self, invoice: SupplierInvoice, payload: SupplierInvoiceCreate, order: PurchaseOrder | None
    ) -> list[SupplierInvoiceLine]:
        """With the totals of the invoice, which have to be the paper's."""
        await self._check_goods(payload, order)
        currency = found(await get_currency(self.session, invoice.currency_code))
        lines = [
            SupplierInvoiceLine(
                purchase_order_line_id=each.order_line_id,
                quantity=each.quantity,
                unit_price=each.unit_price,
                amount=rounded(each.quantity * each.unit_price, currency.minor_units),
            )
            for each in payload.lines
        ] + [
            SupplierInvoiceLine(
                charge_kind=each.kind, description=each.description, amount=each.amount
            )
            for each in payload.charges
        ]
        for position, line in enumerate(lines, start=1):
            line.id, line.position = uuid.uuid7(), position
            line.organization_id = invoice.organization_id
            line.supplier_invoice_id = invoice.id
        invoice.lines_total = sum((line.amount for line in lines), _NOTHING)
        invoice.rounding = invoice.total - invoice.lines_total - invoice.tax_total
        # Each line, and the tax, may be rounded by the paper in another way.
        allowed = (len(lines) + 1) * Decimal(1).scaleb(-currency.minor_units)
        if abs(invoice.rounding) > allowed:
            raise invalid("total", FieldErrorCode.INCORRECT)
        if invoice.lines_total > MAX_TOTAL:
            raise invalid("total", FieldErrorCode.OUT_OF_RANGE)
        return lines

    async def _check_goods(
        self, payload: SupplierInvoiceCreate, order: PurchaseOrder | None
    ) -> None:
        if not payload.lines and not payload.charges:
            raise invalid("lines", FieldErrorCode.REQUIRED)
        known: Collection[uuid.UUID] = ()
        if order is not None:
            of_order = PurchaseOrderLine.purchase_order_id == order.id
            known = {line.id for line in await self.desk.orders.lines.all(of_order)}
        details = [
            field_detail(f"lines.{index}.order_line_id", FieldErrorCode.INVALID_REFERENCE)
            for index, each in enumerate(payload.lines)
            if each.order_line_id not in known
        ]
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
