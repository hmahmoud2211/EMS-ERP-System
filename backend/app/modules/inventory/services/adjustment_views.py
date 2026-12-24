"""Builds the read models of adjustments and counts, with a fixed number of queries for a page
(D-163)."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.inventory.enums import AdjustmentReason, CountStatus
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountLine,
    StockAdjustment,
    StockAdjustmentLine,
    StockOperation,
)
from app.modules.inventory.schemas.adjustments import (
    ADJUSTMENT_COST_FIELDS,
    StockAdjustmentLineRead,
    StockAdjustmentListItem,
    StockAdjustmentRead,
)
from app.modules.inventory.schemas.counts import (
    CountAdjustment,
    CountLineRead,
    InventoryCountListItem,
    InventoryCountRead,
)
from app.modules.inventory.services.access import sees_costs
from app.modules.inventory.services.counts import CountService
from app.modules.inventory.services.places import StockNames
from app.modules.inventory.services.requests import people_of, request_fields
from app.modules.organizations.interface import Organization
from app.modules.users.interface import user_summaries
from app.shared.models.second_person import DecisionStatus
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import money
from app.shared.services.masking import without


class AdjustmentViews:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.names = StockNames(session, access.organization_id)

    async def items(self, adjustments: Sequence[StockAdjustment]) -> list[StockAdjustmentListItem]:
        return [StockAdjustmentListItem(**row) for row in await self._rows(adjustments)]

    async def read(self, adjustment: StockAdjustment) -> StockAdjustmentRead:
        operations = RecordRepository(self.session, StockOperation, self.organization_id)
        operation = await operations.one(StockOperation.adjustment_id == adjustment.id)
        [row] = await self._rows([adjustment])
        return StockAdjustmentRead(
            **row,
            lines=await self._lines(adjustment),
            operation_id=operation.id if operation else None,
        )

    async def _lines(self, adjustment: StockAdjustment) -> list[StockAdjustmentLineRead]:
        records = RecordRepository(self.session, StockAdjustmentLine, self.organization_id)
        lines = await records.all(
            StockAdjustmentLine.adjustment_id == adjustment.id,
            order_by=(StockAdjustmentLine.position,),
        )
        products = await self.names.products({each.product_id for each in lines})
        places = await self.names.places({each.location_id for each in lines})
        organization = await self.session.get_one(Organization, self.organization_id)
        currency = organization.base_currency_code
        costs = await sees_costs(self.session, self.access, adjustment.warehouse_id)
        reads = [
            StockAdjustmentLineRead(
                id=each.id,
                product=products[each.product_id],
                location=places[each.location_id],
                lot_number=each.lot_number,
                serial_number=each.serial_number,
                quantity=each.quantity,
                unit_cost=money(each.unit_cost, currency),
            )
            for each in lines
        ]
        return reads if costs else [without(each, ADJUSTMENT_COST_FIELDS) for each in reads]

    async def _rows(self, adjustments: Sequence[StockAdjustment]) -> list[dict[str, Any]]:
        warehouses = await self.names.warehouses({each.warehouse_id for each in adjustments})
        people = await people_of(self.session, adjustments)
        return [
            {
                "id": each.id,
                "number": each.number,
                "warehouse": warehouses[each.warehouse_id],
                "reason": AdjustmentReason(each.reason),
                "note": each.note,
                "count_id": each.count_id,
                **request_fields(each, people),
            }
            for each in adjustments
        ]


class CountViews:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.counts = CountService(session, access)
        self.names = StockNames(session, access.organization_id)

    async def items(self, counts: Sequence[InventoryCount]) -> list[InventoryCountListItem]:
        return [InventoryCountListItem(**row) for row in await self._rows(counts)]

    async def read(self, count: InventoryCount) -> InventoryCountRead:
        total, counted = await self.counts.progress(count.id)
        made = await self.counts.adjustment(count.id)
        adjustment = (
            CountAdjustment(id=made.id, number=made.number, status=DecisionStatus(made.status))
            if made
            else None
        )
        [row] = await self._rows([count])
        return InventoryCountRead(
            **row, line_count=total, counted_line_count=counted, adjustment=adjustment
        )

    async def lines(
        self, count: InventoryCount, lines: Sequence[InventoryCountLine]
    ) -> list[CountLineRead]:
        products = await self.names.counted({each.product_id for each in lines})
        places = await self.names.places({each.location_id for each in lines})
        is_open = count.status == CountStatus.OPEN
        return [
            CountLineRead(
                id=each.id,
                product=products[each.product_id],
                location=places[each.location_id],
                lot_number=each.lot_number,
                serial_number=each.serial_number,
                counted_quantity=each.counted_quantity,
                counted_at=each.counted_at,
                expected_quantity=None if is_open else each.expected_quantity,
            )
            for each in lines
        ]

    async def _rows(self, counts: Sequence[InventoryCount]) -> list[dict[str, Any]]:
        warehouses = await self.names.warehouses({each.warehouse_id for each in counts})
        authors: dict[uuid.UUID, Any] = await user_summaries(
            self.session, {each.created_by_id for each in counts if each.created_by_id}
        )
        return [
            {
                "id": each.id,
                "number": each.number,
                "warehouse": warehouses[each.warehouse_id],
                "status": CountStatus(each.status),
                "note": each.note,
                "created_by": authors.get(each.created_by_id) if each.created_by_id else None,
                "created_at": each.created_at,
                "completed_at": each.completed_at,
                "version": each.version,
            }
            for each in counts
        ]
