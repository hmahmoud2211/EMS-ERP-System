"""What people saw while they counted (D-163)."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountLine,
    Product,
    StorageLocation,
)
from app.modules.inventory.repositories.stock import Label, StockRepository
from app.modules.inventory.schemas.counts import CountedLine, CountLinesPut
from app.modules.inventory.services.bins import NOTHING
from app.modules.inventory.services.counts import CountService
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.tracked import ONE
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate


class CountLines:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.counts = CountService(session, access)
        self.lines = RecordRepository(session, InventoryCountLine, access.organization_id)

    async def page(
        self, count_id: uuid.UUID, query: ListQuery
    ) -> tuple[InventoryCount, Page[InventoryCountLine]]:
        count = await self.counts.get(count_id)
        # Joined for the order: the bins as people walk past them.
        statement = (
            self.lines.scoped(InventoryCountLine.count_id == count_id)
            .join(StorageLocation, StorageLocation.id == InventoryCountLine.location_id)
            .join(Product, Product.id == InventoryCountLine.product_id)
        )
        return count, await paginate(self.session, statement, query)

    async def put(
        self, count_id: uuid.UUID, payload: CountLinesPut
    ) -> tuple[InventoryCount, list[InventoryCountLine]]:
        """Several people count at once, so it takes no version: the last word on a place holds."""
        count = await self.counts.open_one(count_id)
        await self._check(payload.lines, count.warehouse_id)
        labels = [_label(each) for each in payload.lines]
        products = {label.product_id for label in labels}
        locations = {label.location_id for label in labels}
        stock = StockRepository(self.session, self.organization_id)
        expected = await stock.labelled(locations, products)
        there = await self.lines.all(
            InventoryCountLine.count_id == count_id,
            InventoryCountLine.product_id.in_(products),
            InventoryCountLine.location_id.in_(locations),
        )
        known = {_label(line): line for line in there}
        saved = []
        for label, each in zip(labels, payload.lines, strict=True):
            line = known.get(label)
            if line is None:
                line = InventoryCountLine(
                    id=uuid.uuid7(),
                    organization_id=self.organization_id,
                    count_id=count_id,
                    **label._asdict(),
                )
                self.session.add(line)
            line.expected_quantity = expected.get(label, NOTHING)
            line.counted_quantity = each.counted_quantity
            line.counted_at = datetime.now(UTC)
            line.counted_by_id = self.access.principal.user_id
            saved.append(line.id)
        await self.session.commit()
        fresh = {each.id: each for each in await self.lines.all(InventoryCountLine.id.in_(saved))}
        return count, [fresh[line_id] for line_id in saved]

    async def _check(self, lines: Sequence[CountedLine], warehouse_id: uuid.UUID) -> None:
        checks = LineChecks(self.session, self.organization_id)
        named = [_line(number, each, warehouse_id) for number, each in enumerate(lines)]
        await checks.check_bins(named)
        await checks.check_products(named)
        seen: set[Label] = set()
        for each, line in zip(lines, named, strict=True):
            if each.serial_number and each.counted_quantity not in {NOTHING, ONE}:
                checks.wrong(line.at("counted_quantity"), FieldErrorCode.OUT_OF_RANGE)
            if _label(each) in seen:
                checks.wrong(line.field, FieldErrorCode.NOT_UNIQUE)
            seen.add(_label(each))
        checks.references.raise_if_any()


def _label(line: CountedLine | InventoryCountLine) -> Label:
    return Label(line.product_id, line.location_id, line.lot_number, line.serial_number)


def _line(number: int, each: CountedLine, warehouse_id: uuid.UUID) -> Line:
    # Something seen in a bin that is out of use is for whoever uses the bin again.
    seen = each.counted_quantity > 0
    return Line(
        f"lines.{number}",
        each.product_id,
        ONE if each.serial_number else each.counted_quantity,
        each.lot_number,
        [each.serial_number] if each.serial_number else [],
        (Bin("location_id", each.location_id, warehouse_id, arrives=seen),),
        quantity_field="counted_quantity",
        serial_field="serial_number",
    )
