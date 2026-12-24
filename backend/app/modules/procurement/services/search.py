"""Suppliers, purchase requests, requests for quotation, purchase orders, goods receipts, and
suppliers' invoices in global search (D-094), for whoever sees them."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.procurement.models import (
    GOODS_RECEIPT,
    PURCHASE_ORDER,
    PURCHASE_REQUEST,
    RFQ,
    SUPPLIER,
    SUPPLIER_INVOICE,
    GoodsReceipt,
    PurchaseOrder,
    PurchaseRequest,
    Rfq,
    Supplier,
    SupplierInvoice,
)
from app.modules.procurement.permissions import SUPPLIER_INVOICES_VIEW, VIEW
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, _: ModuleRegistry, caller: Caller
) -> Select[Supplier] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    return RecordRepository(session, Supplier, caller.organization_id).scoped()


async def _describe(_: AsyncSession, suppliers: Sequence[Supplier]) -> list[Found]:
    return [
        Found(supplier.name_en, supplier.name_ar, supplier.number, supplier.number)
        for supplier in suppliers
    ]


async def _visible_requests(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[PurchaseRequest] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = RequestDesk(session, registry, caller)
    return desk.requests.scoped(await desk.reached(VIEW))


async def _describe_requests(_: AsyncSession, requests: Sequence[PurchaseRequest]) -> list[Found]:
    return [Found.plain(request.title, request.number) for request in requests]


async def _visible_rfqs(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Rfq] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = RfqDesk(RequestDesk(session, registry, caller))
    return desk.rfqs.scoped(await desk.reached())


async def _describe_rfqs(_: AsyncSession, rfqs: Sequence[Rfq]) -> list[Found]:
    return [Found.plain(rfq.title, rfq.number) for rfq in rfqs]


async def _visible_orders(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[PurchaseOrder] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = OrderDesk(RfqDesk(RequestDesk(session, registry, caller)))
    return desk.orders.scoped(await desk.reached())


async def _describe_orders(_: AsyncSession, orders: Sequence[PurchaseOrder]) -> list[Found]:
    return [Found.plain(order.title, order.number) for order in orders]


async def _visible_receipts(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[GoodsReceipt] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = ReceiptDesk(OrderDesk(RfqDesk(RequestDesk(session, registry, caller))))
    return desk.receipts.scoped(await desk.reached())


async def _describe_receipts(_: AsyncSession, receipts: Sequence[GoodsReceipt]) -> list[Found]:
    """By the supplier's own number, where there is one."""
    return [Found.plain(each.delivery_note or each.number, each.number) for each in receipts]


async def _visible_invoices(
    session: AsyncSession, _: ModuleRegistry, caller: Caller
) -> Select[SupplierInvoice] | None:
    if not await may(caller, SUPPLIER_INVOICES_VIEW):
        return None
    return RecordRepository(session, SupplierInvoice, caller.organization_id).scoped()


async def _describe_invoices(_: AsyncSession, invoices: Sequence[SupplierInvoice]) -> list[Found]:
    return [Found.plain(each.supplier_invoice_no, each.number) for each in invoices]


SOURCES: Final[tuple[SearchSource[Any], ...]] = (
    SearchSource(
        *(SUPPLIER, "/procurement/suppliers/{id}", Supplier.id, Supplier.search_text),
        *(_visible, _describe),
    ),
    SearchSource(
        *(PURCHASE_REQUEST, "/procurement/requests/{id}"),
        *(PurchaseRequest.id, PurchaseRequest.search_text),
        *(_visible_requests, _describe_requests),
    ),
    SearchSource(
        *(RFQ, "/procurement/rfqs/{id}", Rfq.id, Rfq.search_text),
        *(_visible_rfqs, _describe_rfqs),
    ),
    SearchSource(
        *(PURCHASE_ORDER, "/procurement/orders/{id}"),
        *(PurchaseOrder.id, PurchaseOrder.search_text),
        *(_visible_orders, _describe_orders),
    ),
    SearchSource(
        *(GOODS_RECEIPT, "/procurement/receipts/{id}"),
        *(GoodsReceipt.id, GoodsReceipt.search_text),
        *(_visible_receipts, _describe_receipts),
    ),
    SearchSource(
        *(SUPPLIER_INVOICE, "/procurement/invoices/{id}"),
        *(SupplierInvoice.id, SupplierInvoice.search_text),
        *(_visible_invoices, _describe_invoices),
    ),
)
