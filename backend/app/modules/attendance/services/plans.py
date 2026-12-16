"""What employees are to work, day by day (D-103): loads what `plan` decides from."""

import uuid
from collections import defaultdict
from collections.abc import Mapping
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import ScheduleAssignment, Shift, ShiftAssignment, WorkSchedule
from app.modules.attendance.plan import GivenSchedule, GivenShift, PlannedDay, Roster, Work
from app.modules.attendance.repositories.schedules import ScheduleRepository
from app.modules.attendance.schemas.work_days import DayHoliday, DayWork, EmployeeWorkDays, WorkDay
from app.modules.attendance.services.assignment_views import locations_of
from app.modules.calendar.interface import work_schedule
from app.modules.employees.interface import Employment, employees_in
from app.modules.organizations.interface import Organization
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.fields import clock
from app.shared.schemas.period import Period
from app.shared.services.records import found
from app.shared.services.scope import OrgScope


async def plans(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Mapping[uuid.UUID, Employment],
    period: Period,
) -> dict[uuid.UUID, list[PlannedDay]]:
    """Each one's days within the period, from the day they joined to their last. A fixed number of
    queries, and a few more for each branch."""
    schedules = await _schedules(session, organization_id, employed, period)
    shifts = await _shifts(session, organization_id, employed, period)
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


async def work_days(
    session: AsyncSession, scope: OrgScope, employee_id: uuid.UUID, period: Period
) -> EmployeeWorkDays:
    """`404` for an employee the scope doesn't reach."""
    employed = await employees_in(session, scope, [employee_id])
    employment = found(employed.get(employee_id))
    days = (await plans(session, scope.organization_id, employed, period))[employee_id]
    places = {day.work.business_location_id for day in days if day.work is not None}
    locations = await locations_of(session, scope.organization_id, places)

    def work(of: Work) -> DayWork:
        zone = ZoneInfo(of.timezone)
        return DayWork.model_validate(
            {
                "start_time": clock(of.starts_at.astimezone(zone).time()),
                "end_time": clock(of.ends_at.astimezone(zone).time()),
                "timezone": of.timezone,
                "starts_at": of.starts_at,
                "ends_at": of.ends_at,
                "break_minutes": of.break_minutes,
                "work_mode": of.work_mode,
                "business_location": locations.get(of.business_location_id),
                "shift": of.shift,
            }
        )

    return EmployeeWorkDays(
        employee=employment.summary,
        days=[
            WorkDay(
                date=day.date,
                kind=day.kind,
                source=day.source,
                work=work(day.work) if day.work is not None else None,
                holiday=DayHoliday.model_validate(day.holiday) if day.holiday else None,
            )
            for day in days
        ],
    )
