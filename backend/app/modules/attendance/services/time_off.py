"""Days that another module excuses an employee from (D-107): approved leave, for one.

Saying so again replaces what was said of the same record, so giving no days takes it back. Days
that were already recorded are counted again: an absence becomes leave, and leave that was taken
back may become an absence.
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import DayPart
from app.modules.attendance.models import TimeOff
from app.modules.attendance.repositories.time_off import TimeOffRepository
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.recalculation import count_again
from app.modules.attendance.services.record_keeping import lock_employee
from app.modules.employees.interface import employees_in
from app.shared.schemas.period import Period
from app.shared.services.scope import DataScope, OrgScope


@dataclass(frozen=True, slots=True)
class TimeOffSource:
    """The record that excuses an employee."""

    organization_id: uuid.UUID
    employee_id: uuid.UUID
    # Such as `leave.request`.
    entity_type: str
    entity_id: uuid.UUID


async def excuse(
    session: AsyncSession, source: TimeOffSource, days: Mapping[date, DayPart], now: datetime
) -> None:
    """In the caller's transaction, and under the employee's lock, which it takes."""
    await lock_employee(session, source.employee_id)
    repository = TimeOffRepository(session, source.organization_id)
    before = {each.work_date: each for each in await repository.of(*_record(source))}
    changed = {on for on in {*before, *days} if on not in before or before[on].part != days.get(on)}
    if not changed:
        return
    for on in changed & before.keys():
        await session.delete(before[on])
    await session.flush()  # Before what takes their place: a day has each part once.
    session.add_all(_time_off(source, on, days[on]) for on in sorted(changed) if on in days)
    await session.flush()
    await _count_again(session, source, changed, now)


async def _count_again(
    session: AsyncSession, source: TimeOffSource, changed: set[date], now: datetime
) -> None:
    scope = OrgScope(source.organization_id, DataScope.ORGANIZATION)
    employed = await employees_in(session, scope, [source.employee_id])
    period = Period(min(changed), max(changed))
    planned = await plans(session, source.organization_id, employed, period)
    of_days = {
        employee_id: [day for day in days if day.date in changed]
        for employee_id, days in planned.items()
    }
    await count_again(session, source.organization_id, of_days, now)


def _record(source: TimeOffSource) -> tuple[str, uuid.UUID]:
    return source.entity_type, source.entity_id


def _time_off(source: TimeOffSource, on: date, part: DayPart) -> TimeOff:
    return TimeOff(
        id=uuid.uuid7(),
        organization_id=source.organization_id,
        employee_id=source.employee_id,
        work_date=on,
        part=part,
        source_type=source.entity_type,
        source_id=source.entity_id,
    )
