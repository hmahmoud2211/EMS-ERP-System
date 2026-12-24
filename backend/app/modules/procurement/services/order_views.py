"""Builds the read models of purchase orders, with a fixed number of queries per page (D-169)."""

import uuid
from collections.abc import Collection
from decimal import Decimal

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.inventory.interface import named_products, named_units, named_warehouses
from app.modules.procurement.enums import INVOICE_PAYABLE, PurchaseOrderStatus
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PurchaseOrder,
    PurchaseOrderRevision,
    SupplierContact,
)
from app.modules.procurement.repositories.invoices import billed_of
from app.modules.procurement.repositories.orders import lines_with_requested
from app.modules.procurement.schemas.orders import (
    PurchaseOrderLineRead,
    PurchaseOrderListItem,
    PurchaseOrderRead,
    PurchaseOrderRevisionLine,
    PurchaseOrderRevisionRead,
)
from app.modules.procurement.schemas.rfqs import RfqContact, RfqRequestSummary
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.procurement.services.comparison import line_amount
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_lines import OrderLines
from app.modules.users.interface import user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import Money, money


async def order_items(
    desk: OrderDesk, orders: Collection[PurchaseOrder], *, prices: bool
) -> list[PurchaseOrderListItem]:
    requests = await desk.requests.requests.among({each.purchase_request_id for each in orders})
    suppliers = await desk.sourcing.suppliers.among({each.supplier_id for each in orders})
    return [
        PurchaseOrderListItem(
            id=each.id,
            number=each.number,
            title=each.title,
            supplier=SupplierSummary.model_validate(suppliers[each.supplier_id]),
            purchase_request=RfqRequestSummary.model_validate(requests[each.purchase_request_id]),
            status=PurchaseOrderStatus(each.status),
            revision_no=each.revision_no,
            expected_on=each.expected_on,
            total=money(each.total, each.currency_code) if prices else None,
            version=each.version,
            created_at=each.created_at,
            updated_at=each.updated_at,
        )
        for each in orders
    ]


async def order_read(desk: OrderDesk, order: PurchaseOrder) -> PurchaseOrderRead:
    """With its lines, its approval, and what the caller may do with it."""
    session, organization_id = desk.session, desk.organization_id
    prices = await desk.sees_prices() or await desk.reviews(order.id)
    [item] = await order_items(desk, [order], prices=prices)
    people = await user_summaries(
        session, {each for each in (order.made_by_id, order.approved_by_id) if each}
    )
    contact = None
    if order.contact_id is not None:
        contacts = RecordRepository(session, SupplierContact, organization_id)
        contact = await contacts.get(order.contact_id)
    warehouses = await named_warehouses(
        session, organization_id, {order.warehouse_id} if order.warehouse_id else set()
    )
    state = await current_approval(session, organization_id, PURCHASE_ORDER, order.id)
    return PurchaseOrderRead(
        **dict(item),
        quotation_id=order.quotation_id,
        price_basis=await OrderLines(desk).basis(order),
        made_by=people.get(order.made_by_id),
        contact=RfqContact.model_validate(contact) if contact else None,
        warehouse=warehouses.get(order.warehouse_id) if order.warehouse_id else None,
        delivery_address=order.delivery_address,
        delivery_terms=order.delivery_terms,
        shipping_method=order.shipping_method,
        tracking_reference=order.tracking_reference,
        payment_terms_days=order.payment_terms_days,
        payment_terms_note=order.payment_terms_note,
        notes=order.notes,
        lines=await _lines(desk, order, prices=prices),
        delivery_cost=order.delivery_cost if prices else None,
        lines_total=order.lines_total if prices else None,
        committed=money(order.committed_total, order.currency_code) if prices else None,
        revisions=await _revisions(desk, order) if prices else [],
        submitted_at=order.submitted_at,
        approved_at=order.approved_at,
        approved_by=people.get(order.approved_by_id) if order.approved_by_id else None,
        sent_at=order.sent_at,
        closed_at=order.closed_at,
        close_reason=order.close_reason,
        cancelled_at=order.cancelled_at,
        cancel_reason=order.cancel_reason,
        approval=RecordApproval.model_validate(state) if state is not None else None,
        can_manage=await desk.may_manage(),
        can_view_prices=prices,
    )


async def _lines(
    desk: OrderDesk, order: PurchaseOrder, *, prices: bool
) -> list[PurchaseOrderLineRead]:
    session, organization_id = desk.session, desk.organization_id
    lines = await lines_with_requested(session, organization_id, order.id)
    products = await named_products(
        session, organization_id, {asked.product_id for _, asked in lines if asked.product_id}
    )
    units = await named_units(session, organization_id, {asked.unit_id for _, asked in lines})
    billed = await billed_of(session, organization_id, order.id, INVOICE_PAYABLE)
    quoted: dict[uuid.UUID, object] = dict(await OrderLines(desk).quoted(order)) if prices else {}
    return [
        PurchaseOrderLineRead.model_validate(
            {
                "id": line.id,
                "request_line_id": asked.id,
                "product": products.get(asked.product_id) if asked.product_id else None,
                "description": asked.description,
                "unit": units[asked.unit_id],
                "quantity": line.quantity,
                "received_quantity": line.received_quantity,
                "billed_quantity": billed.get(line.id, Decimal(0)),
                "expected_on": line.expected_on,
                "note": line.note,
                "unit_price": line.unit_price if prices else None,
                "amount": line_amount(line.quantity, line.unit_price) if prices else None,
                "quoted_unit_price": quoted.get(asked.id),
            }
        )
        for line, asked in lines
    ]


async def _revisions(desk: OrderDesk, order: PurchaseOrder) -> list[PurchaseOrderRevisionRead]:
    """The last one first."""
    revisions = await desk.revisions.all(
        PurchaseOrderRevision.purchase_order_id == order.id,
        order_by=(PurchaseOrderRevision.revision_no.desc(),),
    )
    people = await user_summaries(desk.session, {each.changed_by_id for each in revisions})
    return [
        PurchaseOrderRevisionRead(
            revision_no=each.revision_no,
            status=PurchaseOrderStatus(each.status),
            total=Money(amount=each.total, currency=order.currency_code),
            lines=[PurchaseOrderRevisionLine.model_validate(line) for line in each.lines],
            reason=each.reason,
            changed_by=people.get(each.changed_by_id),
            created_at=each.created_at,
        )
        for each in revisions
    ]
