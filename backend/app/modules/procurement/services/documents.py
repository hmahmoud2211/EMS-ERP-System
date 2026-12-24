"""Suppliers keep documents of the library, such as certificates and agreements, and so do purchase
requests, requests for quotation, suppliers' quotations, such as the quotation as it came, purchase
orders, goods receipts, such as the delivery note, and suppliers' invoices, such as the paper
(D-125, D-166 to D-171). Whoever sees the
record sees them, as the documents module decides, and whoever may change it links them. Those of a
quotation or an order are for whoever may see its prices."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.procurement.models import (
    GOODS_RECEIPT,
    PURCHASE_ORDER,
    PURCHASE_REQUEST,
    RFQ,
    SUPPLIER,
    SUPPLIER_INVOICE,
    SUPPLIER_QUOTATION,
    GoodsReceipt,
    Supplier,
    SupplierInvoice,
    SupplierQuotation,
)
from app.modules.procurement.permissions import (
    INSPECTIONS_RECORD,
    PRICES_VIEW,
    RECEIPTS_CREATE,
    RFQS_MANAGE,
    SUPPLIER_INVOICES_MANAGE,
    SUPPLIER_INVOICES_VIEW,
    SUPPLIERS_MANAGE,
    VIEW,
)
from app.modules.procurement.repositories.suppliers import SupplierRepository
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.linked_records import LinkTarget


async def _reads(session: AsyncSession, caller: Caller, supplier_id: uuid.UUID) -> bool:
    if await caller.grant_for(VIEW) is None:
        return False
    suppliers = SupplierRepository(session, caller.organization_id)
    return await suppliers.any(Supplier.id == supplier_id)


async def _changes(session: AsyncSession, caller: Caller, supplier_id: uuid.UUID) -> bool:
    suppliers = SupplierRepository(session, caller.organization_id)
    if await suppliers.get(supplier_id, lock=True) is None:
        return False
    return await may(caller, SUPPLIERS_MANAGE)


async def _reads_quotation(session: AsyncSession, caller: Caller, quotation_id: uuid.UUID) -> bool:
    quotations = RecordRepository(session, SupplierQuotation, caller.organization_id)
    return await may(caller, PRICES_VIEW) and await quotations.any(
        SupplierQuotation.id == quotation_id
    )


async def _changes_quotation(
    session: AsyncSession, caller: Caller, quotation_id: uuid.UUID
) -> bool:
    quotations = RecordRepository(session, SupplierQuotation, caller.organization_id)
    if await quotations.get(quotation_id, lock=True) is None:
        return False
    return await may(caller, RFQS_MANAGE)


async def _reads_invoice(session: AsyncSession, caller: Caller, invoice_id: uuid.UUID) -> bool:
    invoices = RecordRepository(session, SupplierInvoice, caller.organization_id)
    return await may(caller, SUPPLIER_INVOICES_VIEW) and await invoices.any(
        SupplierInvoice.id == invoice_id
    )


async def _changes_invoice(session: AsyncSession, caller: Caller, invoice_id: uuid.UUID) -> bool:
    invoices = RecordRepository(session, SupplierInvoice, caller.organization_id)
    if await invoices.get(invoice_id, lock=True) is None:
        return False
    return await may(caller, SUPPLIER_INVOICES_MANAGE)


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    async def reads(session: AsyncSession, caller: Caller, request_id: uuid.UUID) -> bool:
        return await RequestDesk(session, registry, caller).seen(request_id) is not None

    async def changes(session: AsyncSession, caller: Caller, request_id: uuid.UUID) -> bool:
        desk = RequestDesk(session, registry, caller)
        if await desk.requests.get(request_id, lock=True) is None:
            return False
        return await desk.may_manage(request_id)

    async def reads_rfq(session: AsyncSession, caller: Caller, rfq_id: uuid.UUID) -> bool:
        return await RfqDesk(RequestDesk(session, registry, caller)).seen(rfq_id) is not None

    async def changes_rfq(session: AsyncSession, caller: Caller, rfq_id: uuid.UUID) -> bool:
        desk = RfqDesk(RequestDesk(session, registry, caller))
        if await desk.rfqs.get(rfq_id, lock=True) is None:
            return False
        return await may(caller, RFQS_MANAGE)

    async def reads_order(session: AsyncSession, caller: Caller, order_id: uuid.UUID) -> bool:
        desk = OrderDesk(RfqDesk(RequestDesk(session, registry, caller)))
        if await desk.seen(order_id) is None:
            return False
        return await desk.sees_prices() or await desk.reviews(order_id)

    async def changes_order(session: AsyncSession, caller: Caller, order_id: uuid.UUID) -> bool:
        desk = OrderDesk(RfqDesk(RequestDesk(session, registry, caller)))
        if await desk.orders.get(order_id, lock=True) is None:
            return False
        return await desk.may_manage()

    async def reads_receipt(session: AsyncSession, caller: Caller, receipt_id: uuid.UUID) -> bool:
        desk = ReceiptDesk(OrderDesk(RfqDesk(RequestDesk(session, registry, caller))))
        return await desk.seen(receipt_id) is not None

    async def changes_receipt(session: AsyncSession, caller: Caller, receipt_id: uuid.UUID) -> bool:
        """Whoever may receive for it, or inspect it."""
        desk = ReceiptDesk(OrderDesk(RfqDesk(RequestDesk(session, registry, caller))))
        for permission in (RECEIPTS_CREATE, INSPECTIONS_RECORD):
            if await desk.receipts.any(
                GoodsReceipt.id == receipt_id, await desk.reached(permission)
            ):
                return True
        return False

    return (
        LinkTarget(SUPPLIER, _reads, _changes),
        LinkTarget(PURCHASE_REQUEST, reads, changes),
        LinkTarget(RFQ, reads_rfq, changes_rfq),
        LinkTarget(PURCHASE_ORDER, reads_order, changes_order),
        LinkTarget(GOODS_RECEIPT, reads_receipt, changes_receipt),
        LinkTarget(SUPPLIER_QUOTATION, _reads_quotation, _changes_quotation),
        LinkTarget(SUPPLIER_INVOICE, _reads_invoice, _changes_invoice),
    )
