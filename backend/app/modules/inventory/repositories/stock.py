"""Queries for the ledger of stock and its running totals (Rule §11: never commits)."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, NamedTuple

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import (
    Lot,
    ProductCost,
    SerialNumber,
    StockMove,
    StockQuant,
    StorageLocation,
)


@dataclass(frozen=True, slots=True)
class Held:
    """Of a product, in one warehouse."""

    warehouse_id: uuid.UUID
    quantity: Decimal
    reserved: Decimal
    damaged: Decimal


class Label(NamedTuple):
    """A place, as people see it: a product in a bin, with the numbers on its label."""

    product_id: uuid.UUID
    location_id: uuid.UUID
    lot_number: str | None
    serial_number: str | None


class StockRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def lock_costs(
        self, product_ids: Collection[uuid.UUID], currency_code: str
    ) -> dict[uuid.UUID, ProductCost]:
        """The products' running totals, made where there are none yet. Everything that moves a
        product takes its row first, in one order: two moves of one product run one after the
        other, and two operations never wait for each other."""
        ordered = sorted(product_ids)
        rows = [
            {
                "id": uuid.uuid7(),
                "organization_id": self.organization_id,
                "product_id": product_id,
                "currency_code": currency_code,
            }
            for product_id in ordered
        ]
        await self.session.execute(insert(ProductCost).values(rows).on_conflict_do_nothing())
        statement = (
            select(ProductCost)
            .where(
                ProductCost.organization_id == self.organization_id,
                ProductCost.product_id.in_(ordered),
            )
            .order_by(ProductCost.product_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        costs = (await self.session.execute(statement)).scalars()
        return {cost.product_id: cost for cost in costs}

    async def lock_quants(
        self,
        product_ids: Collection[uuid.UUID],
        location_ids: Collection[uuid.UUID],
        serial_ids: Collection[uuid.UUID],
    ) -> Sequence[StockQuant]:
        """What the bins hold of the products: of those with serial numbers, only these items."""
        statement = (
            select(StockQuant)
            .where(
                StockQuant.organization_id == self.organization_id,
                StockQuant.product_id.in_(product_ids),
                StockQuant.location_id.in_(location_ids),
                or_(StockQuant.serial_id.is_(None), StockQuant.serial_id.in_(serial_ids)),
            )
            .order_by(StockQuant.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalars().all()

    async def returned(self, move_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, Decimal]:
        """How much of each issue's move came back. Those nothing came back of aren't in it."""
        statement = (
            select(StockMove.returned_move_id, func.sum(StockMove.quantity))
            .where(
                StockMove.organization_id == self.organization_id,
                StockMove.returned_move_id.in_(move_ids),
            )
            .group_by(StockMove.returned_move_id)
        )
        rows: Any = await self.session.execute(statement)
        return dict(rows.all())

    async def holds_stock(self, *conditions: Any) -> bool:
        """Whether any bin that matches has something in it, or may go below zero."""
        statement = (
            select(StockQuant.id)
            .join(StorageLocation, StorageLocation.id == StockQuant.location_id)
            .where(
                StockQuant.organization_id == self.organization_id,
                or_(StockQuant.quantity != 0, StockQuant.negative_limit > 0),
                *conditions,
            )
            .limit(1)
        )
        return await self.session.scalar(statement) is not None

    async def by_warehouse(self, product_id: uuid.UUID, *conditions: Any) -> list[Held]:
        """How much of the product is in each warehouse that has some, or owes some."""
        statement = (
            select(
                StorageLocation.warehouse_id,
                func.sum(StockQuant.quantity),
                func.sum(StockQuant.reserved_quantity),
                func.coalesce(
                    func.sum(StockQuant.quantity).filter(StorageLocation.holds_damaged), 0
                ),
            )
            .join(StorageLocation, StorageLocation.id == StockQuant.location_id)
            .where(
                StockQuant.organization_id == self.organization_id,
                StockQuant.product_id == product_id,
                StockQuant.quantity != 0,
                *conditions,
            )
            .group_by(StorageLocation.warehouse_id)
        )
        rows: Any = await self.session.execute(statement)
        return [Held(*row) for row in rows]

    async def labelled(
        self, location_ids: Collection[uuid.UUID], product_ids: Collection[uuid.UUID] | None = None
    ) -> dict[Label, Decimal]:
        """What is in the bins, by the lots and serial numbers on the labels."""
        statement = (
            select(
                StockQuant.product_id,
                StockQuant.location_id,
                Lot.number,
                SerialNumber.number,
                StockQuant.quantity,
            )
            .outerjoin(Lot, Lot.id == StockQuant.lot_id)
            .outerjoin(SerialNumber, SerialNumber.id == StockQuant.serial_id)
            .where(
                StockQuant.organization_id == self.organization_id,
                StockQuant.location_id.in_(location_ids),
                StockQuant.quantity != 0,
            )
        )
        if product_ids is not None:
            statement = statement.where(StockQuant.product_id.in_(product_ids))
        rows: Any = await self.session.execute(statement)
        return {Label(*place): quantity for *place, quantity in rows}
