"""Days that HR gives or takes by hand (D-107): those somebody had left when the organization
started here, for one. An entry of the ledger like any other, with its reason."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models import LeaveLedgerEntry
from app.modules.leave.schemas.balances import LeaveAdjustmentCreate
from app.modules.leave.services.assessing import LeaveAssessor
from app.modules.leave.services.entries import check_employee
from app.modules.leave.services.settling import settle
from app.modules.leave.services.setup import LeaveClock, lock_employees


async def adjust(
    session: AsyncSession, access: AccessContext, payload: LeaveAdjustmentCreate, now: datetime
) -> LeaveLedgerEntry:
    """Never one's own. It may leave less than nothing, such as for days taken in advance."""
    await check_employee(session, access, payload.employee_id)
    await lock_employees(session, [payload.employee_id])
    assessor = await LeaveAssessor.at(session, access.organization_id, now)
    leave_type = (await assessor.accounts.types()).get(payload.leave_type_id)
    if leave_type is None or not leave_type.has_balance:
        _refuse("leave_type_id", FieldErrorCode.INVALID_REFERENCE)
    _check_day(payload, assessor.clock)
    if not payload.days:
        _refuse("days", FieldErrorCode.OUT_OF_RANGE)
    entry = LeaveLedgerEntry(
        organization_id=access.organization_id,
        kind=LeaveEntryKind.ADJUSTMENT,
        **payload.model_dump(),
    )
    session.add(entry)
    employment = await assessor.employment(payload.employee_id)
    await settle(session, assessor.accounts, {payload.employee_id: employment})
    await session.commit()
    await session.refresh(entry)
    return entry


def _check_day(payload: LeaveAdjustmentCreate, clock: LeaveClock) -> None:
    first, last = clock.year.start, clock.today
    if not first <= payload.effective_on <= last:
        bounds = {"min": first.isoformat(), "max": last.isoformat()}
        _refuse("effective_on", FieldErrorCode.OUT_OF_RANGE, bounds)


def _refuse(field: str, code: FieldErrorCode, params: dict[str, str] | None = None) -> None:
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code, params)])
