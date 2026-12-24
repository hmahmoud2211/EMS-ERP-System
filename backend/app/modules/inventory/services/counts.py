"""Counts of a warehouse (D-163). People say what they saw, bin by bin, while the warehouse goes on
working: each line keeps what the ledger said at that moment beside it. Completing the count makes
an adjustment of the differences, which somebody else approves (SoD-08)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import AdjustmentReason, CountStatus
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountLine,
    StockAdjustment,
    StorageLocation,
    Warehouse,
)
from app.modules.inventory.repositories.labelled import LabelledStock
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.counts import InventoryCountCreate
from app.modules.inventory.services.adjustments import AdjustmentService
from app.modules.inventory.services.corrections import Difference, try_out
from app.modules.inventory.services.numbers import next_count_number
from app.modules.inventory.services.operations import check_warehouse
from app.shared.models.second_person import DecisionStatus
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import ReferenceCheck, found
from app.shared.services.versioning import ensure_version


class CountService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.counts = RecordRepository(session, InventoryCount, access.organization_id)
        self.lines = RecordRepository(session, InventoryCountLine, access.organization_id)
        self.reach = StockReach(access.scope)
        self.reached = self.reach.in_warehouse(InventoryCount.warehouse_id)

    async def page(self, query: ListQuery) -> Page[InventoryCount]:
        return await paginate(self.session, self.counts.scoped(self.reached), query)

    async def get(self, count_id: uuid.UUID, *, lock: bool = False) -> InventoryCount:
        mine = InventoryCount.id == count_id
        return found(await self.counts.one(mine, self.reached, lock=lock))

    async def open_one(self, count_id: uuid.UUID) -> InventoryCount:
        """Locked, and still being counted."""
        count = await self.get(count_id, lock=True)
        if count.status != CountStatus.OPEN:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return count

    async def create(self, payload: InventoryCountCreate) -> InventoryCount:
        """With a line for everything that the ledger says is there."""
        await self._hold_warehouse(payload.warehouse_id)
        bins = await self._bins(payload)
        expected = await LabelledStock(self.session, self.organization_id).now(bins)
        now = datetime.now(UTC).date()
        count = InventoryCount(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_count_number(self.session, self.organization_id, now),
            warehouse_id=payload.warehouse_id,
            note=payload.note,
        )
        self.session.add(count)
        await self.session.flush()  # Before its lines, which refer to it.
        self.session.add_all(
            InventoryCountLine(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                count_id=count.id,
                **label._asdict(),
            )
            for label in expected
        )
        return await self._committed(count.id)

    async def complete(self, count_id: uuid.UUID, version: int) -> InventoryCount:
        count = await self.open_one(count_id)
        ensure_version(count.version, version)
        of_it = InventoryCountLine.count_id == count_id
        if await self.lines.any(of_it, InventoryCountLine.counted_quantity.is_(None)):
            raise inventory_error(InventoryError.COUNT_INCOMPLETE)
        await check_warehouse(
            self.session, self.access.scope, "warehouse_id", count.warehouse_id, arrives=False
        )
        differing = InventoryCountLine.counted_quantity != InventoryCountLine.expected_quantity
        differences = [
            _difference(line)
            for line in await self.lines.all(of_it, differing, order_by=(InventoryCountLine.id,))
        ]
        note = count.note
        if differences:
            await try_out(self.session, self.organization_id, count.warehouse_id, differences)
        count.status = CountStatus.COMPLETED
        count.completed_at = datetime.now(UTC)
        if differences:
            await AdjustmentService(self.session, self.access).ask(
                count.warehouse_id, AdjustmentReason.COUNT, note, differences, count_id
            )
        return await self._committed(count_id)

    async def cancel(self, count_id: uuid.UUID, version: int) -> InventoryCount:
        count = await self.open_one(count_id)
        ensure_version(count.version, version)
        count.status = CountStatus.CANCELLED
        return await self._committed(count_id)

    async def progress(self, count_id: uuid.UUID) -> tuple[int, int]:
        """How many lines it has, and how many of them are counted."""
        statement = select(func.count(), func.count(InventoryCountLine.counted_quantity)).where(
            InventoryCountLine.organization_id == self.organization_id,
            InventoryCountLine.count_id == count_id,
        )
        total, counted = (await self.session.execute(statement)).one()
        return total, counted

    async def adjustment(self, count_id: uuid.UUID) -> StockAdjustment | None:
        adjustments = RecordRepository(self.session, StockAdjustment, self.organization_id)
        return await adjustments.one(StockAdjustment.count_id == count_id)

    async def _hold_warehouse(self, warehouse_id: uuid.UUID) -> None:
        """Its differences would be adjusted twice if two counts of it ran at once, or if one began
        before the last one's differences are decided on."""
        warehouses = RecordRepository(self.session, Warehouse, self.organization_id)
        warehouse = await warehouses.one(
            Warehouse.id == warehouse_id, self.reach.warehouses(), lock=True
        )
        references = ReferenceCheck()
        references.check("warehouse_id", warehouse)
        references.raise_if_any()
        undecided = select(StockAdjustment.count_id).where(
            StockAdjustment.organization_id == self.organization_id,
            StockAdjustment.warehouse_id == warehouse_id,
            StockAdjustment.status == DecisionStatus.PENDING,
            StockAdjustment.count_id.is_not(None),
        )
        if await self.counts.any(
            InventoryCount.warehouse_id == warehouse_id,
            or_(InventoryCount.status == CountStatus.OPEN, InventoryCount.id.in_(undecided)),
        ):
            raise inventory_error(InventoryError.COUNT_IN_PROGRESS)

    async def _bins(self, payload: InventoryCountCreate) -> set[uuid.UUID]:
        bins = RecordRepository(self.session, StorageLocation, self.organization_id)
        inside = await bins.all(StorageLocation.warehouse_id == payload.warehouse_id)
        known = {each.id for each in inside}
        references = ReferenceCheck()
        for number, location_id in enumerate(payload.location_ids):
            if location_id not in known:
                references.check(f"location_ids.{number}", None)
        references.raise_if_any()
        return set(payload.location_ids) or known

    async def _committed(self, count_id: uuid.UUID) -> InventoryCount:
        await self.session.commit()
        return await self.get(count_id)


def _difference(line: InventoryCountLine) -> Difference:
    """Named by the line, so whoever completes the count can tell which one is refused."""
    counted, expected = line.counted_quantity, line.expected_quantity
    if counted is None or expected is None:
        raise inventory_error(InventoryError.COUNT_INCOMPLETE)
    return Difference(
        f"lines.{line.id}",
        line.product_id,
        line.location_id,
        line.lot_number,
        line.serial_number,
        counted - expected,
    )
