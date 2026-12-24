"""Queries for suppliers' invoices (D-171). Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection
from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.enums import INVOICE_STANDS, ChargeKind, SupplierInvoiceStatus
from app.modules.procurement.models import (
    LandedCost,
    LandedCostLine,
    SupplierInvoice,
    SupplierInvoiceLine,
)


async def billed_of(
    session: AsyncSession,
    organization_id: uuid.UUID,
    order_id: uuid.UUID,
    statuses: Collection[SupplierInvoiceStatus],
    *,
    but: uuid.UUID | None = None,
) -> dict[uuid.UUID, Decimal]:
    """How much of each line of the order its invoices bill. `but` is one to leave out."""
    statement = (
        select(SupplierInvoiceLine.purchase_order_line_id, func.sum(SupplierInvoiceLine.quantity))
        .join(SupplierInvoice, SupplierInvoice.id == SupplierInvoiceLine.supplier_invoice_id)
        .where(
            SupplierInvoice.organization_id == organization_id,
            SupplierInvoice.purchase_order_id == order_id,
            SupplierInvoice.status.in_(statuses),
            SupplierInvoiceLine.purchase_order_line_id.is_not(None),
        )
        .group_by(SupplierInvoiceLine.purchase_order_line_id)
    )
    if but is not None:
        statement = statement.where(SupplierInvoice.id != but)
    rows = await session.execute(statement)
    return {line_id: billed for line_id, billed in rows if line_id and billed}


async def delivery_billed(
    session: AsyncSession, organization_id: uuid.UUID, order_id: uuid.UUID, but: uuid.UUID
) -> Decimal:
    """What the order's other invoices bill for its delivery."""
    statement = (
        select(func.sum(SupplierInvoiceLine.amount))
        .join(SupplierInvoice, SupplierInvoice.id == SupplierInvoiceLine.supplier_invoice_id)
        .where(
            SupplierInvoice.organization_id == organization_id,
            SupplierInvoice.purchase_order_id == order_id,
            SupplierInvoice.id != but,
            SupplierInvoice.status.in_(INVOICE_STANDS),
            SupplierInvoiceLine.charge_kind == ChargeKind.DELIVERY,
        )
    )
    return (await session.execute(statement)).scalar_one() or Decimal(0)


async def is_invoiced(
    session: AsyncSession, organization_id: uuid.UUID, order_id: uuid.UUID
) -> bool:
    return bool(
        await session.scalar(
            select(
                exists().where(
                    SupplierInvoice.organization_id == organization_id,
                    SupplierInvoice.purchase_order_id == order_id,
                    SupplierInvoice.status.in_(INVOICE_STANDS),
                )
            )
        )
    )


async def landed_on(
    session: AsyncSession, organization_id: uuid.UUID, line_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """The charges spread over each line of a receipt, in the base currency."""
    statement = (
        select(LandedCostLine.goods_receipt_line_id, func.sum(LandedCostLine.amount))
        .join(LandedCost, LandedCost.id == LandedCostLine.landed_cost_id)
        .where(
            LandedCostLine.organization_id == organization_id,
            LandedCostLine.goods_receipt_line_id.in_(line_ids),
            LandedCost.undone_at.is_(None),
        )
        .group_by(LandedCostLine.goods_receipt_line_id)
    )
    return {row[0]: row[1] for row in await session.execute(statement)}
