"""Counting recorded days again (D-104): after a holiday that was declared late, hours that were
wrong, a shift swapped after the fact, another grace, or leave (`time_off`). Their stays stay as
they are."""

import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.attendance.assessment import expect
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.schemas.days import RECALCULATED_DAYS, AttendanceDaysRecalculate
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.record_keeping import RecordKeeper, lock_employees
from app.modules.employees.interface import employees_in
from app.shared.schemas.period import checked_period


async def recalculate(
    session: AsyncSession, access: AccessContext, payload: AttendanceDaysRecalculate, now: datetime
) -> int:
    """How many days changed. All the employees are in reach, or nothing changes."""
    organization_id = access.organization_id
    period = checked_period(payload.start_date, payload.end_date, RECALCULATED_DAYS)
    employed = await employees_in(session, access.scope, payload.employee_ids)
    _check_known(payload.employee_ids, set(employed))
    await lock_employees(session, employed)
    planned = await plans(session, organization_id, employed, period)
    changed = await count_again(session, organization_id, planned, now)
    await session.commit()
    return changed


async def count_again(
    session: AsyncSession,
    organization_id: uuid.UUID,
    planned: Mapping[uuid.UUID, Sequence[PlannedDay]],
    now: datetime,
) -> int:
    """Those of the days that were recorded, with their plan as it is now. The caller holds the
    employees' locks, and commits."""
    keeper = RecordKeeper(
        session, organization_id, await settings_of(session, organization_id), now
    )
    records = await DayViews(session, organization_id).records(planned)
    stays = await keeper.repository.stays([record.id for record in records.values()])
    for employee_id, days in planned.items():
        for day in days:
            record = records.get((employee_id, day.date))
            if record is not None:
                expect(record, day)
                keeper.settle(record, stays.get(record.id, []))
    return sum(session.is_modified(record) for record in records.values())


def _check_known(asked: list[uuid.UUID], known: set[uuid.UUID]) -> None:
    details = [
        field_detail(f"employee_ids.{index}", FieldErrorCode.INVALID_REFERENCE)
        for index, employee_id in enumerate(asked)
        if employee_id not in known
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
