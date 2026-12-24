"""Queries for requests for quotation. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.models import (
    PurchaseRequestLine,
    RfqLine,
    RfqSupplier,
    SupplierQuotation,
)


async def lines_with_wanted(
    session: AsyncSession, organization_id: uuid.UUID, rfq_id: uuid.UUID
) -> list[tuple[uuid.UUID, PurchaseRequestLine]]:
    """Each line's id with what the purchase request says, in its order."""
    statement = (
        select(RfqLine.id, PurchaseRequestLine)
        .join(PurchaseRequestLine, PurchaseRequestLine.id == RfqLine.purchase_request_line_id)
        .where(RfqLine.organization_id == organization_id, RfqLine.rfq_id == rfq_id)
        .order_by(PurchaseRequestLine.position)
    )
    return [(row[0], row[1]) for row in await session.execute(statement)]


async def quantities_of(
    session: AsyncSession, organization_id: uuid.UUID, rfq_id: uuid.UUID
) -> dict[uuid.UUID, Decimal]:
    """How much is asked for on each line."""
    lines = await lines_with_wanted(session, organization_id, rfq_id)
    return {line_id: wanted.quantity for line_id, wanted in lines}


async def counts_of(
    session: AsyncSession, organization_id: uuid.UUID, rfq_ids: Collection[uuid.UUID]
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, int]]:
    """How many suppliers each asks, and how many have quoted."""

    async def count(model: type[RfqSupplier | SupplierQuotation]) -> dict[uuid.UUID, int]:
        statement = (
            select(model.rfq_id, func.count())
            .where(model.organization_id == organization_id, model.rfq_id.in_(rfq_ids))
            .group_by(model.rfq_id)
        )
        return {row[0]: row[1] for row in await session.execute(statement)}

    return await count(RfqSupplier), await count(SupplierQuotation)
