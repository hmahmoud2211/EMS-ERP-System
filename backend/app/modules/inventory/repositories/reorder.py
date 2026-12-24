"""Queries for the points where a product is ordered again (D-163)."""

import uuid
from collections.abc import Collection
from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import (
    Product,
    ReorderRule,
    StockQuant,
    StorageLocation,
    Warehouse,
)
from app.modules.organizations.interface import RecordStatus


def available() -> ColumnElement[Decimal]:
    """What a rule's warehouse has of its product that can be used: neither reserved nor
    damaged."""
    usable = (
        select(func.coalesce(func.sum(StockQuant.quantity - StockQuant.reserved_quantity), 0))
        .join(StorageLocation, StorageLocation.id == StockQuant.location_id)
        .where(
            StockQuant.organization_id == ReorderRule.organization_id,
            StockQuant.product_id == ReorderRule.product_id,
            StorageLocation.warehouse_id == ReorderRule.warehouse_id,
            StorageLocation.holds_damaged.is_(False),
        )
        .correlate(ReorderRule)
    )
    return usable.scalar_subquery()


def due() -> tuple[ColumnElement[bool], ...]:
    """Those to order now. Joined with the product and the warehouse, which have to be in use."""
    return (
        available() <= ReorderRule.reorder_point,
        Product.status == RecordStatus.ACTIVE,
        Warehouse.status == RecordStatus.ACTIVE,
    )


async def available_for(
    session: AsyncSession, organization_id: uuid.UUID, rule_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    statement = select(ReorderRule.id, available()).where(
        ReorderRule.organization_id == organization_id, ReorderRule.id.in_(rule_ids)
    )
    rows: Any = await session.execute(statement)
    return dict(rows.all())
