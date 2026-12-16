"""The attendance report (D-104): each employee's days of a period, added up.

A recorded day counts with the plan its record keeps. One that wasn't recorded counts with the
plan as it is now, and shows apart once it is over: nothing is taken for an absence that wasn't
recorded as one.
"""

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import AttendanceStatus, DayPart
from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.moments import is_over
from app.modules.attendance.plan import PlannedDay, planned_minutes
from app.modules.attendance.schemas.days import AttendanceReportItem
from app.modules.attendance.services.day_parts import counted_overtime
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.plans import plans
from app.modules.employees.interface import Employment, employed_page
from app.shared.schemas.period import Period
from app.shared.services.query import ListQuery, Page
from app.shared.services.scope import OrgScope

_HALF: Final = Decimal("0.5")


async def report(
    session: AsyncSession, scope: OrgScope, query: ListQuery, period: Period, now: datetime
) -> tuple[Page[Employment], list[AttendanceReportItem]]:
    """Everyone in reach who was employed on any of the days."""
    page = await employed_page(session, scope, query, period.start, period.end)
    employed = {each.summary.id: each for each in page.items}
    planned = await plans(session, scope.organization_id, employed, period)
    views = DayViews(session, scope.organization_id)
    records = await views.records(planned)
    overtime = await views.repository.overtime(records.keys())
    items = []
    for employee_id, each in employed.items():
        days = planned[employee_id]
        mine = {
            day.date: record for day in days if (record := records.get((employee_id, day.date)))
        }
        counted = sum(
            counted_overtime(record, overtime.get((employee_id, on), 0))
            for on, record in mine.items()
        )
        totals = _totals(days, mine, now)
        items.append(
            AttendanceReportItem(employee=each.summary, overtime_minutes=counted, **totals)
        )
    return page, items


def _totals(
    days: Sequence[PlannedDay], records: Mapping[date, AttendanceRecord], now: datetime
) -> dict[str, Any]:
    kept = list(records.values())
    unrecorded = [day for day in days if day.date not in records and day.work is not None]
    to_work = [record for record in kept if record.planned_ends_at is not None]
    excused = [record.time_off for record in kept]
    excused += [day.time_off for day in days if day.date not in records]
    came = (AttendanceStatus.OPEN, AttendanceStatus.PRESENT, AttendanceStatus.INCOMPLETE)

    def count(*statuses: AttendanceStatus) -> int:
        return sum(record.status in statuses for record in kept)

    return {
        "planned_days": len(to_work) + len(unrecorded),
        "planned_minutes": sum(record.planned_minutes for record in to_work)
        + sum(planned_minutes(day) for day in unrecorded),
        "attended_days": count(*came),
        "absent_days": count(AttendanceStatus.ABSENT),
        "leave_days": sum(
            (Decimal(1) if part == DayPart.FULL else _HALF for part in excused if part is not None),
            Decimal(0),
        ),
        "incomplete_days": count(AttendanceStatus.INCOMPLETE),
        "unrecorded_days": sum(is_over(day, now) for day in unrecorded),
        "worked_minutes": sum(record.worked_minutes for record in kept),
        "late_days": sum(record.late_minutes > 0 for record in kept),
        "late_minutes": sum(record.late_minutes for record in kept),
        "early_leave_days": sum(record.early_leave_minutes > 0 for record in kept),
        "early_leave_minutes": sum(record.early_leave_minutes for record in kept),
        "extra_minutes": sum(record.extra_minutes for record in kept),
    }
