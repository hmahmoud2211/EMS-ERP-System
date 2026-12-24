"""What is in the bins by the labels on it, as people see it when they count (D-163, D-165)."""

import uuid
from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, NamedTuple

from sqlalchemy import literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import Lot, SerialNumber, StockMove, StockQuant


class Label(NamedTuple):
    """A place, as people see it: a product in a bin, with the numbers on its label."""

    product_id: uuid.UUID
    location_id: uuid.UUID
    lot_number: str | None
    serial_number: str | None


@dataclass(frozen=True, slots=True)
class Ledger:
    """What the bins hold now, and what moved since some moment."""

    now: dict[Label, Decimal]
    # What each move added to the place, or took from it with a minus.
    since: dict[Label, list[tuple[datetime, Decimal]]]

    def held(self, label: Label, at: datetime | None) -> Decimal:
        """What was in the place then: what is there now, without what moved afterwards."""
        held = self.now.get(label, Decimal(0))
        if at is None:
            return held
        return held - sum(moved for when, moved in self.since.get(label, []) if when > at)


class LabelledStock:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def now(self, location_ids: Collection[uuid.UUID]) -> dict[Label, Decimal]:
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
        rows: Any = await self.session.execute(statement)
        return {Label(*place): quantity for *place, quantity in rows}

    async def since(
        self,
        location_ids: Collection[uuid.UUID],
        product_ids: Collection[uuid.UUID],
        since: datetime,
    ) -> Ledger:
        """What is in the bins, and every move from or to them since. Read by one statement, so
        that a move that is recorded meanwhile is in both or in neither."""
        quants = select(
            StockQuant.product_id,
            StockQuant.location_id,
            StockQuant.lot_id,
            StockQuant.serial_id,
            StockQuant.quantity,
            literal(None, StockMove.created_at.type).label("moved_at"),
        ).where(
            StockQuant.organization_id == self.organization_id,
            StockQuant.location_id.in_(location_ids),
            StockQuant.product_id.in_(product_ids),
        )
        moves = [
            select(
                StockMove.product_id,
                end,
                StockMove.lot_id,
                StockMove.serial_id,
                quantity,
                StockMove.created_at,
            ).where(
                StockMove.organization_id == self.organization_id,
                end.in_(location_ids),
                StockMove.product_id.in_(product_ids),
                StockMove.created_at > since,
            )
            for end, quantity in (
                (StockMove.to_location_id, StockMove.quantity),
                (StockMove.from_location_id, -StockMove.quantity),
            )
        ]
        found = union_all(quants, *moves).subquery()
        statement = (
            select(
                found.c.product_id,
                found.c.location_id,
                Lot.number,
                SerialNumber.number,
                found.c.quantity,
                found.c.moved_at,
            )
            .outerjoin(Lot, Lot.id == found.c.lot_id)
            .outerjoin(SerialNumber, SerialNumber.id == found.c.serial_id)
        )
        rows: Any = await self.session.execute(statement)
        ledger = Ledger({}, defaultdict(list))
        for *place, quantity, moved_at in rows:
            if moved_at is None:
                ledger.now[Label(*place)] = quantity
            else:
                ledger.since[Label(*place)].append((moved_at, quantity))
        return ledger
