"""Employees' days, for whoever may see them (D-103, D-104): one employee's, or everybody's of one
date. `404` for an employee the scope doesn't reach."""

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.schemas.days import AttendanceBoardItem, EmployeeAttendanceDays
from app.modules.attendance.schemas.work_days import EmployeeWorkDays
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.plans import plans
from app.modules.employees.interface import Employment, employed_page, employees_in
from app.shared.schemas.period import Period
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found
from app.shared.services.scope import OrgScope


async def _planned(
    session: AsyncSession, scope: OrgScope, employee_id: uuid.UUID, period: Period
) -> tuple[Employment, list[PlannedDay]]:
    employed = await employees_in(session, scope, [employee_id])
    employment = found(employed.get(employee_id))
    planned = await plans(session, scope.organization_id, employed, period)
    return employment, planned[employee_id]


async def work_days(
    session: AsyncSession, scope: OrgScope, employee_id: uuid.UUID, period: Period
) -> EmployeeWorkDays:
    """What they are to work."""
    employment, days = await _planned(session, scope, employee_id, period)
    views = DayViews(session, scope.organization_id)
    return EmployeeWorkDays(employee=employment.summary, days=await views.planned(days))


async def attendance_days(
    session: AsyncSession, scope: OrgScope, employee_id: uuid.UUID, period: Period
) -> EmployeeAttendanceDays:
    """What they were to work, and what they did."""
    employment, days = await _planned(session, scope, employee_id, period)
    views = DayViews(session, scope.organization_id)
    recorded = await views.recorded({employee_id: days})
    return EmployeeAttendanceDays(employee=employment.summary, days=recorded[employee_id])


async def board(
    session: AsyncSession, scope: OrgScope, query: ListQuery, on: date
) -> tuple[Page[Employment], list[AttendanceBoardItem]]:
    """Everyone in reach who was employed on the date, with their day."""
    page = await employed_page(session, scope, query, on, on)
    employed = {each.summary.id: each for each in page.items}
    planned = await plans(session, scope.organization_id, employed, Period(on, on))
    days = await DayViews(session, scope.organization_id).recorded(planned)
    items = [
        AttendanceBoardItem(employee=each.summary, day=days[employee_id][0])
        for employee_id, each in employed.items()
    ]
    return page, items
