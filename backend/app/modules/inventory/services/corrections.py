"""Puts the ledger right (D-163): what an adjustment says is missing goes out, and then what it
says is there too comes in, so an item that lies in another bin than the ledger says can be put
right by one adjustment."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.enums import SerialStatus
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.tracked import TrackedItems, places


@dataclass(frozen=True, slots=True)
class Difference:
    # What the request calls it, such as `lines.0`.
    field: str
    product_id: uuid.UUID
    location_id: uuid.UUID
    lot_number: str | None
    serial_number: str | None
    # Found with a plus, missing with a minus.
    quantity: Decimal
    unit_cost: Decimal | None = None


class Corrections:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.ledger = StockLedger(session, organization_id)
        self.checks = LineChecks(session, organization_id)
        self.tracked = TrackedItems(session, organization_id)

    async def make(self, warehouse_id: uuid.UUID, differences: Sequence[Difference]) -> None:
        lines = [_line(each, warehouse_id) for each in differences]
        await self.checks.check_bins(lines)
        await self.checks.check_products(lines)
        self.checks.references.raise_if_any()
        await self.ledger.open({line.product_id for line in lines})
        await self.tracked.load(lines)
        pairs = list(zip(differences, lines, strict=True))
        lost = [
            (each, self.tracked.known(line, SerialStatus.SCRAPPED)[0])
            for each, line in pairs
            if each.quantity < 0
        ]
        seen = [(each, self.tracked.found(line)) for each, line in pairs if each.quantity > 0]
        await self.ledger.load([item for _, item in (*lost, *seen)], places(lines))
        for each, item in lost:
            self.ledger.lose(item, each.location_id)
        # Out of the one bin before it is in the other: the database allows an item in one only.
        await self.ledger.bins.keep()
        for each, item in seen:
            cost = self.ledger.unit_cost(each.field, each.product_id, each.unit_cost)
            self.ledger.find(item, each.location_id, cost)


async def try_out(
    session: AsyncSession,
    organization_id: uuid.UUID,
    warehouse_id: uuid.UUID,
    differences: Sequence[Difference],
) -> None:
    """Whether the ledger would take them as it is now, so that nobody is asked to approve what
    can't be done. Nothing of it stays, and nobody else waits for it afterwards."""
    savepoint = await session.begin_nested()
    try:
        await Corrections(session, organization_id).make(warehouse_id, differences)
        await session.flush()
    finally:
        await savepoint.rollback()


def _line(each: Difference, warehouse_id: uuid.UUID) -> Line:
    place = Bin("location_id", each.location_id, warehouse_id, arrives=each.quantity > 0)
    return Line(
        each.field,
        each.product_id,
        abs(each.quantity),
        each.lot_number,
        [each.serial_number] if each.serial_number else [],
        (place,),
        serial_field="serial_number",
    )
