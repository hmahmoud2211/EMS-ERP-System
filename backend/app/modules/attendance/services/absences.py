"""Absences (D-104): whoever was to work and wasn't recorded, where the organization has said from
which day they are. An absence is a record like any other: a correction, or another plan, changes
it.

Each run looks at the days of the last three, so one that is missed over a weekend is made up for.
Whoever is suspended isn't absent. What falls outside shows in the report as not recorded.
"""

import uuid
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from itertools import batched
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.moments import is_over
from app.modules.attendance.permissions import MODULE_ID
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.repositories.due import absence_starts
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.record_keeping import RecordKeeper, lock_employees
from app.modules.employees.interface import Employment, employed_during
from app.shared.schemas.period import Period
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.jobs import JobContext

BATCH_SIZE: Final = 100
LOOK_BACK: Final = timedelta(days=3)

type _Days = dict[uuid.UUID, list[PlannedDay]]


async def record_absences(context: JobContext, now: datetime) -> int:
    async with context.sessions() as session:
        starts = await absence_starts(session)
    return sum([await _of(context, each, start, now) for each, start in starts.items()])


async def _of(context: JobContext, organization_id: uuid.UUID, start: date, now: datetime) -> int:
    period = Period(max(start, now.date() - LOOK_BACK), now.date())
    registry = context.registry
    source = ConfigurationSource(registry.feature_flags, registry.configuration_reader)
    async with context.sessions() as session:
        current = await source.for_organization(session, organization_id)
        if period.start > period.end or not current.module_enabled(MODULE_ID):
            return 0
        employed = await employed_during(session, organization_id, period.start, period.end)
    recorded = 0
    for some in batched([each for each in employed if each.is_active], BATCH_SIZE, strict=False):
        async with context.sessions() as session:
            recorded += await _record(session, organization_id, some, period, now)
            await session.commit()
    return recorded


async def _record(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Sequence[Employment],
    period: Period,
    now: datetime,
) -> int:
    by_id = {each.summary.id: each for each in employed}
    planned = await plans(session, organization_id, by_id, period)
    over = {
        employee_id: [day for day in days if day.work is not None and is_over(day, now)]
        for employee_id, days in planned.items()
    }
    views = DayViews(session, organization_id)
    missing = await _unrecorded(views, over)
    await lock_employees(session, missing)
    missing = await _unrecorded(views, missing)  # Somebody's phone may have come first.
    settings = await settings_of(session, organization_id)
    keeper = RecordKeeper(session, organization_id, settings, now)
    absences: list[AttendanceRecord] = []
    for employee_id, days in missing.items():
        for day in days:
            absences.append(keeper.begin(employee_id, day))
            await keeper.close(absences[-1], [])
    session.add_all(absences)
    return len(absences)


async def _unrecorded(views: DayViews, days: _Days) -> _Days:
    """Only those with any left."""
    records = await views.records(days)
    left = {
        employee_id: [day for day in of_one if (employee_id, day.date) not in records]
        for employee_id, of_one in days.items()
    }
    return {employee_id: of_one for employee_id, of_one in left.items() if of_one}
