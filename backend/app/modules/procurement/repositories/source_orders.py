"""What was ordered for another module's record (ACCOUNTING_RULES §6, D-137)."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.enums import PurchaseOrderStatus
from app.modules.procurement.models import PurchaseOrder, PurchaseOrderLine, PurchaseRequest

_SCALE = 4
_ALL_CAME = (PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.BILLED)


@dataclass(frozen=True, slots=True)
class OrderedFor:
    """In one currency, before tax. What comes moves from `committed` to `received` at exactly its
    price, and the delivery cost once all of it came, so their sum stays the order's total."""

    currency_code: str
    committed: Decimal
    received: Decimal


async def ordered_for(
    session: AsyncSession,
    organization_id: uuid.UUID,
    source_type: str,
    source_id: uuid.UUID,
    *,
    but_request: uuid.UUID | None = None,
) -> list[OrderedFor]:
    """By approved orders. `but_request` leaves out those of one purchase request."""
    came = (
        select(
            PurchaseOrderLine.purchase_order_id.label("order_id"),
            func.sum(
                func.round(
                    PurchaseOrderLine.received_quantity * PurchaseOrderLine.unit_price, _SCALE
                )
            ).label("worth"),
        )
        .where(PurchaseOrderLine.organization_id == organization_id)
        .group_by(PurchaseOrderLine.purchase_order_id)
        .subquery()
    )
    received = case(
        (PurchaseOrder.status.in_(_ALL_CAME), PurchaseOrder.total),
        else_=func.coalesce(came.c.worth, 0),
    )
    conditions = [
        PurchaseOrder.organization_id == organization_id,
        PurchaseRequest.source_type == source_type,
        PurchaseRequest.source_id == source_id,
    ]
    if but_request is not None:
        conditions.append(PurchaseRequest.id != but_request)
    statement = (
        select(
            PurchaseOrder.currency_code,
            func.coalesce(func.sum(PurchaseOrder.committed_total), 0),
            func.sum(received),
        )
        .join(PurchaseRequest, PurchaseRequest.id == PurchaseOrder.purchase_request_id)
        .outerjoin(came, came.c.order_id == PurchaseOrder.id)
        .where(*conditions)
        .group_by(PurchaseOrder.currency_code)
        .order_by(PurchaseOrder.currency_code)
    )
    rows = await session.execute(statement)
    return [OrderedFor(row[0], Decimal(row[1]), Decimal(row[2])) for row in rows]
