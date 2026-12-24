"""Adjustments (D-163): somebody says what the ledger should have said, and somebody else approves
it (SoD-08). Only then does stock move, in the transaction that approves it."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import AdjustmentReason, MoveKind
from app.modules.inventory.models import StockAdjustment, StockAdjustmentLine
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.adjustments import StockAdjustmentCreate
from app.modules.inventory.services.access import sees_costs
from app.modules.inventory.services.corrections import Corrections, Difference, try_out
from app.modules.inventory.services.lines import LineChecks
from app.modules.inventory.services.numbers import next_adjustment_number
from app.modules.inventory.services.operations import check_warehouse
from app.modules.inventory.services.requests import decide, withdraw
from app.shared.models.second_person import DecisionStatus
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.second_person import ApproveRequest, RejectRequest
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found


class AdjustmentService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.adjustments = RecordRepository(session, StockAdjustment, access.organization_id)
        self.reached = StockReach(access.scope).in_warehouse(StockAdjustment.warehouse_id)

    async def page(self, query: ListQuery) -> Page[StockAdjustment]:
        return await paginate(self.session, self.adjustments.scoped(self.reached), query)

    async def get(self, adjustment_id: uuid.UUID, *, lock: bool = False) -> StockAdjustment:
        mine = StockAdjustment.id == adjustment_id
        return found(await self.adjustments.one(mine, self.reached, lock=lock))

    async def create(self, payload: StockAdjustmentCreate) -> StockAdjustment:
        warehouse_id = payload.warehouse_id
        await self._check_warehouse(warehouse_id)
        self._check_meaning(payload)
        if any(each.unit_cost is not None for each in payload.lines) and not await sees_costs(
            self.session, self.access, warehouse_id
        ):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        differences = [
            Difference(f"lines.{number}", **each.model_dump())
            for number, each in enumerate(payload.lines)
        ]
        await try_out(self.session, self.organization_id, warehouse_id, differences)
        adjustment = await self.ask(warehouse_id, payload.reason, payload.note, differences)
        await self.session.commit()
        return await self.get(adjustment.id)

    async def ask(
        self,
        warehouse_id: uuid.UUID,
        reason: AdjustmentReason,
        note: str | None,
        differences: Sequence[Difference],
        count_id: uuid.UUID | None = None,
    ) -> StockAdjustment:
        """Waits for somebody else, in the caller's transaction."""
        today = datetime.now(UTC).date()
        adjustment = StockAdjustment(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_adjustment_number(self.session, self.organization_id, today),
            warehouse_id=warehouse_id,
            reason=reason,
            note=note,
            count_id=count_id,
            requested_by_id=self.access.principal.user_id,
        )
        self.session.add(adjustment)
        await self.session.flush()  # Before its lines, which refer to it.
        self.session.add_all(
            StockAdjustmentLine(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                adjustment_id=adjustment.id,
                position=position,
                product_id=each.product_id,
                location_id=each.location_id,
                lot_number=each.lot_number,
                serial_number=each.serial_number,
                quantity=each.quantity,
                unit_cost=each.unit_cost,
            )
            for position, each in enumerate(differences, start=1)
        )
        await self.session.flush()
        return adjustment

    async def approve(self, adjustment_id: uuid.UUID, payload: ApproveRequest) -> StockAdjustment:
        """Carries it out, on the stock as it is by now."""
        adjustment = await self.get(adjustment_id, lock=True)
        decide(adjustment, self.access, payload.version, DecisionStatus.APPROVED, payload.note)
        await self._check_warehouse(adjustment.warehouse_id)
        lines = await RecordRepository(self.session, StockAdjustmentLine, self.organization_id).all(
            StockAdjustmentLine.adjustment_id == adjustment_id,
            order_by=(StockAdjustmentLine.position,),
        )
        corrections = Corrections(self.session, self.organization_id)
        await corrections.make(
            adjustment.warehouse_id,
            [_difference(number, each) for number, each in enumerate(lines)],
        )
        await corrections.ledger.close(
            MoveKind.ADJUSTMENT,
            adjustment.warehouse_id,
            adjustment.note,
            adjustment_id=adjustment_id,
        )
        return await self._committed(adjustment_id)

    async def reject(self, adjustment_id: uuid.UUID, payload: RejectRequest) -> StockAdjustment:
        adjustment = await self.get(adjustment_id, lock=True)
        decide(adjustment, self.access, payload.version, DecisionStatus.REJECTED, payload.note)
        return await self._committed(adjustment_id)

    async def cancel(self, adjustment_id: uuid.UUID, version: int) -> StockAdjustment:
        withdraw(await self.get(adjustment_id, lock=True), self.access, version)
        return await self._committed(adjustment_id)

    async def _check_warehouse(self, warehouse_id: uuid.UUID) -> None:
        await check_warehouse(
            self.session, self.access.scope, "warehouse_id", warehouse_id, arrives=False
        )

    def _check_meaning(self, payload: StockAdjustmentCreate) -> None:
        """Whether each quantity goes with the reason, and each cost with what was found."""
        checks = LineChecks(self.session, self.organization_id)
        reason = payload.reason
        if reason == AdjustmentReason.COUNT:
            checks.wrong("reason", FieldErrorCode.INVALID_CHOICE, "only_a_count")
        for number, line in enumerate(payload.lines):
            field = f"lines.{number}"
            takes_out = reason in {AdjustmentReason.DAMAGE, AdjustmentReason.LOSS}
            if line.quantity == 0:
                checks.wrong(f"{field}.quantity", FieldErrorCode.OUT_OF_RANGE, "no_difference")
            elif (takes_out and line.quantity > 0) or (
                reason == AdjustmentReason.FOUND and line.quantity < 0
            ):
                checks.wrong(f"{field}.quantity", FieldErrorCode.INVALID_CHOICE, "wrong_way")
            if line.unit_cost is not None and line.quantity <= 0:
                checks.wrong(f"{field}.unit_cost", FieldErrorCode.INVALID_CHOICE, "cost_of_a_loss")
        checks.references.raise_if_any()

    async def _committed(self, adjustment_id: uuid.UUID) -> StockAdjustment:
        await self.session.commit()
        return await self.get(adjustment_id)


def _difference(number: int, line: StockAdjustmentLine) -> Difference:
    return Difference(
        f"lines.{number}",
        line.product_id,
        line.location_id,
        line.lot_number,
        line.serial_number,
        line.quantity,
        line.unit_cost,
    )
