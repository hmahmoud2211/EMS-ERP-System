"""What the approval engine knows of corrections and overtime, and what its outcomes do to them
(D-089, D-104)."""

from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.models import (
    CORRECTION,
    OVERTIME,
    AttendanceCorrection,
    AttendanceRequest,
    OvertimeRequest,
)
from app.modules.attendance.services.corrected_days import CorrectedDay
from app.modules.attendance.services.record_keeping import lock_employee
from app.modules.calendar.interface import DayKind
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    Fact,
    FactKind,
    Outcome,
)

_STATUSES: Final = {
    Outcome.APPROVED: InstanceStatus.APPROVED,
    Outcome.REJECTED: InstanceStatus.REJECTED,
    Outcome.RETURNED: InstanceStatus.RETURNED,
    Outcome.CANCELLED: InstanceStatus.CANCELLED,
}


async def _decided[ModelT: AttendanceRequest](
    session: AsyncSession, outcome: ApprovalOutcome, model: type[ModelT], now: datetime
) -> ModelT | None:
    """The request with its new status. None for a submission, which changed it already."""
    status = _STATUSES.get(outcome.outcome)
    if status is None:
        return None
    requests = RecordRepository(session, model, outcome.organization_id)
    request = await requests.get(outcome.entity_id)
    if request is None:
        msg = "An approval outlived its request"
        raise LookupError(msg)
    await lock_employee(session, request.employee_id)
    request.status = status
    request.decided_at = now if status is not InstanceStatus.RETURNED else None
    return request


async def apply_correction(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """An approved one takes the place of what was recorded. `409` for the approver when its times
    meet those of another day by now: it is returned instead."""
    now = datetime.now(UTC)
    correction = await _decided(session, outcome, AttendanceCorrection, now)
    if correction is None or correction.status != InstanceStatus.APPROVED:
        return
    day = await CorrectedDay.of(
        session, outcome.organization_id, correction.employee_id, correction.work_date, now
    )
    await day.apply(correction)


async def apply_overtime(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    await _decided(session, outcome, OvertimeRequest, datetime.now(UTC))


APPROVABLES: Final = (
    ApprovableType(
        CORRECTION,
        hook=apply_correction,
        facts=(Fact("days_ago", FactKind.DECIMAL),),
        link="/attendance/corrections/{id}",
    ),
    ApprovableType(
        OVERTIME,
        hook=apply_overtime,
        facts=(
            Fact("minutes", FactKind.DECIMAL),
            Fact("day_kind", FactKind.CHOICE, tuple(DayKind)),
        ),
        link="/attendance/overtime/{id}",
    ),
)
