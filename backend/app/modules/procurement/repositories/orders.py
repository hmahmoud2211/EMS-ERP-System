"""Queries for purchase orders. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection
from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, case, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.enums import ORDER_DEAD, ORDER_SETTLED, PurchaseOrderStatus
from app.modules.procurement.models import (
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderRevision,
    PurchaseRequest,
    PurchaseRequestLine,
    SupplierQuotation,
    SupplierQuotationLine,
)
from app.modules.procurement.models.rfqs import RfqLine


def _stands() -> ColumnElement[bool]:
    """It orders something. One whose change was rejected still stands as it was approved."""
    return or_(PurchaseOrder.status.not_in(ORDER_DEAD), PurchaseOrder.committed_total.is_not(None))


async def ordered_of(
    session: AsyncSession, organization_id: uuid.UUID, request_id: uuid.UUID, but: uuid.UUID | None
) -> dict[uuid.UUID, Decimal]:
    """How much of each line of the purchase request is on an order, drafts too. `but` is the
    order that is being written. Of a closed one, what came counts.

    While an approved order is being changed, the supplier may still deliver what was approved, so
    the greater of the two counts."""
    conditions = [
        PurchaseOrder.organization_id == organization_id,
        PurchaseOrder.purchase_request_id == request_id,
        _stands(),
    ]
    if but is not None:
        conditions.append(PurchaseOrder.id != but)
    lines = (
        select(
            PurchaseOrderLine.purchase_order_id,
            PurchaseOrderLine.purchase_request_line_id,
            case(
                (
                    PurchaseOrder.status == PurchaseOrderStatus.CLOSED,
                    PurchaseOrderLine.received_quantity,
                ),
                else_=PurchaseOrderLine.quantity,
            ),
        )
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderLine.purchase_order_id)
        .where(*conditions)
    )
    on_orders = {(row[0], row[1]): row[2] for row in await session.execute(lines)}
    for order_id, approved in (await _approved_before(session, conditions)).items():
        for line in approved:
            key = order_id, uuid.UUID(line["request_line_id"])
            on_orders[key] = max(on_orders.get(key, Decimal(0)), Decimal(line["quantity"]))
    ordered: dict[uuid.UUID, Decimal] = {}
    for (_, line_id), quantity in on_orders.items():
        ordered[line_id] = ordered.get(line_id, Decimal(0)) + quantity
    return ordered


async def _approved_before(
    session: AsyncSession, conditions: Collection[ColumnElement[bool]]
) -> dict[uuid.UUID, list[dict[str, Any]]]:
    """The lines last approved of the orders whose approved revision is being changed."""
    statement = (
        select(PurchaseOrderRevision.purchase_order_id, PurchaseOrderRevision.lines)
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderRevision.purchase_order_id)
        .where(
            *conditions,
            PurchaseOrder.committed_total.is_not(None),
            PurchaseOrder.status.not_in(ORDER_SETTLED),
            PurchaseOrderRevision.status.in_(ORDER_SETTLED),
        )
        .order_by(PurchaseOrderRevision.revision_no)
    )
    # The last one stays.
    return {row[0]: row[1] for row in await session.execute(statement)}


async def is_ordered(
    session: AsyncSession,
    organization_id: uuid.UUID,
    *,
    request_id: uuid.UUID | None = None,
    rfq_id: uuid.UUID | None = None,
) -> bool:
    """Whether an order stands for the purchase request, or for a quotation of the request for
    quotation."""
    conditions = [
        PurchaseOrder.organization_id == organization_id,
        _stands(),
    ]
    if request_id is not None:
        conditions.append(PurchaseOrder.purchase_request_id == request_id)
    if rfq_id is not None:
        quotations = select(SupplierQuotation.id).where(
            SupplierQuotation.organization_id == organization_id,
            SupplierQuotation.rfq_id == rfq_id,
        )
        conditions.append(PurchaseOrder.quotation_id.in_(quotations))
    return bool(await session.scalar(select(exists().where(*conditions))))


async def quoted_prices(
    session: AsyncSession, organization_id: uuid.UUID, quotation_id: uuid.UUID
) -> dict[uuid.UUID, Decimal]:
    """By the line of the purchase request."""
    statement = (
        select(RfqLine.purchase_request_line_id, SupplierQuotationLine.unit_price)
        .join(SupplierQuotationLine, SupplierQuotationLine.rfq_line_id == RfqLine.id)
        .where(
            RfqLine.organization_id == organization_id,
            SupplierQuotationLine.quotation_id == quotation_id,
        )
    )
    return {row[0]: row[1] for row in await session.execute(statement)}


async def lines_with_requested(
    session: AsyncSession, organization_id: uuid.UUID, order_id: uuid.UUID
) -> list[tuple[PurchaseOrderLine, PurchaseRequestLine]]:
    """Each line with what the purchase request says, in its order."""
    statement = (
        select(PurchaseOrderLine, PurchaseRequestLine)
        .join(
            PurchaseRequestLine,
            PurchaseRequestLine.id == PurchaseOrderLine.purchase_request_line_id,
        )
        .where(
            PurchaseOrderLine.organization_id == organization_id,
            PurchaseOrderLine.purchase_order_id == order_id,
        )
        .order_by(PurchaseRequestLine.position)
        .execution_options(populate_existing=True)
    )
    return [(row[0], row[1]) for row in await session.execute(statement)]


async def committed_by_currency(
    session: AsyncSession, organization_id: uuid.UUID, conditions: Collection[Any]
) -> list[tuple[str, Decimal]]:
    """What approved orders commit to, for those of an order and its purchase request that meet
    the conditions. Never posted to the ledger (ACCOUNTING_RULES §6)."""
    statement = (
        select(PurchaseOrder.currency_code, func.sum(PurchaseOrder.committed_total))
        .join(PurchaseRequest, PurchaseRequest.id == PurchaseOrder.purchase_request_id)
        .where(
            PurchaseOrder.organization_id == organization_id,
            PurchaseOrder.committed_total.is_not(None),
            *conditions,
        )
        .group_by(PurchaseOrder.currency_code)
        .order_by(PurchaseOrder.currency_code)
    )
    rows = await session.execute(statement)
    return [(row[0], row[1] or Decimal(0)) for row in rows]
