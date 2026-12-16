"""What employees are to work, day by day (D-103): loads what `plan` decides from."""

import uuid
from collections import defaultdict
from collections.abc import Mapping
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import ScheduleAssignment, Shift, ShiftAssignment, WorkSchedule
from app.modules.attendance.moments import day_of
from app.modules.attendance.plan import GivenSchedule, GivenShift, PlannedDay, Roster
from app.modules.attendance.repositories.schedules import ScheduleRepository
from app.modules.attendance.repositories.time_off import TimeOffRepository
from app.modules.calendar.interface import work_schedule
from app.modules.employees.interface import Employment
from app.modules.organizations.interface import Organization
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.period import Period


async def plans(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Mapping[uuid.UUID, Employment],
    period: Period,
    *,
    with_time_off: bool = True,
) -> dict[uuid.UUID, list[PlannedDay]]:
    """Each one's days within the period, from the day they joined to their last. A fixed number of
    queries, and a few more for each branch. Without their time off, what they would have worked."""
    schedules = await _schedules(session, organization_id, employed, period)
    shifts = await _shifts(session, organization_id, employed, period)
    time_off = TimeOffRepository(session, organization_id)
    excused = await time_off.days(employed, period) if with_time_off else {}
    organization = await session.get_one(Organization, organization_id)
    calendars = {
        branch_id: await work_schedule(
            session, organization_id, branch_id, period.start, period.end
        )
        for branch_id in {each.branch_id for each in employed.values()}
    }
    planned = {}
    for employee_id, employment in employed.items():
        start = max(period.start, employment.joined_on)
        end = min(period.end, employment.left_on or period.end)
        roster = Roster(
            calendars[employment.branch_id],
            organization.timezone,
            schedules[employee_id],
            shifts[employee_id],
            excused.get(employee_id, {}),
        )
        planned[employee_id] = list(roster.days(start, end))
    return planned


async def _schedules(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Mapping[uuid.UUID, Employment],
    period: Period,
) -> dict[uuid.UUID, list[GivenSchedule]]:
    repository = ScheduleRepository(session, organization_id)
    given = await repository.given(ScheduleAssignment, employed, period.start, period.end)
    ids = {each.work_schedule_id for each in given}
    schedules = await RecordRepository(session, WorkSchedule, organization_id).among(ids)
    days = await repository.shifts_of(ids)
    by_employee = defaultdict(list)
    for each in given:
        schedule = GivenSchedule(
            each, schedules[each.work_schedule_id], days[each.work_schedule_id]
        )
        by_employee[each.employee_id].append(schedule)
    return by_employee


async def _shifts(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Mapping[uuid.UUID, Employment],
    period: Period,
) -> dict[uuid.UUID, list[GivenShift]]:
    repository = ScheduleRepository(session, organization_id)
    given = await repository.given(ShiftAssignment, employed, period.start, period.end)
    ids = {each.shift_id for each in given if each.shift_id is not None}
    shifts = await RecordRepository(session, Shift, organization_id).among(ids)
    by_employee = defaultdict(list)
    for each in given:
        shift = shifts[each.shift_id] if each.shift_id is not None else None
        by_employee[each.employee_id].append(GivenShift(each, shift))
    return by_employee


async def day_at(
    session: AsyncSession, organization_id: uuid.UUID, employment: Employment, at: datetime
) -> PlannedDay | None:
    """The employee's day a moment belongs to. Two days either way are enough for any time zone and
    for a shift of a whole day."""
    around = timedelta(days=2)
    period = Period(at.date() - around, at.date() + around)
    employee_id = employment.summary.id
    planned = await plans(session, organization_id, {employee_id: employment}, period)
    return day_of(planned[employee_id], at)
