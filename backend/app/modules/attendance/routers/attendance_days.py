"""What was worked, for whoever may see it (D-104): an employee's days, everybody's of one date,
and the report of a period."""

import uuid
from typing import Annotated, Final

from fastapi import APIRouter, Depends, Query

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.attendance.routers.common import TAGS, CanManageRecords, CanView, Now
from app.modules.attendance.schemas.days import (
    AttendanceBoardItem,
    AttendanceDaysRecalculate,
    AttendanceDaysRecalculated,
    AttendanceReportItem,
    EmployeeAttendanceDays,
)
from app.modules.attendance.services.days import attendance_days, board
from app.modules.attendance.services.recalculation import recalculate
from app.modules.attendance.services.report import report
from app.modules.employees.interface import EMPLOYED_SPEC
from app.shared.schemas.fields import Day
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.schemas.period import Period, period_of
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
board_query = ListQueryDependency(EMPLOYED_SPEC, besides=("date",))
report_query = ListQueryDependency(EMPLOYED_SPEC, besides=("start_date", "end_date"))
MAX_DAYS: Final = 92
REPORT_DAYS: Final = 31


@router.get("/attendance-days", name="attendance_list_attendance_days")
async def list_attendance_days(
    session: DbSession,
    access: CanView,
    period: Annotated[Period, Depends(period_of(MAX_DAYS))],
    employee_id: Annotated[uuid.UUID, Query(description="Whose days")],
) -> EmployeeAttendanceDays:
    """A day that was recorded has the plan as it was then, and any other the plan as it is now."""
    return await attendance_days(session, access.scope, employee_id, period)


@router.post(
    "/attendance-days/actions/recalculate",
    name="attendance_recalculate_days",
    responses=error_responses(422),
)
async def recalculate_days(
    payload: AttendanceDaysRecalculate, session: DbSession, access: CanManageRecords, now: Now
) -> AttendanceDaysRecalculated:
    """Reads the plan of the days already recorded again: after a holiday that was declared late,
    hours that were wrong, or another grace. When they came and left stays as it is."""
    changed = await recalculate(session, access, payload, now)
    return AttendanceDaysRecalculated(changed_days=changed)


@router.get(
    "/attendance-board", name="attendance_get_board", openapi_extra=board_query.openapi_extra
)
async def get_board(
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(board_query)],
    date: Annotated[Day, Query(description="Which day")],
) -> ListResponse[AttendanceBoardItem]:
    """Everyone in reach who is employed that day, with what they were to work and did."""
    page, items = await board(session, access.scope, query, date)
    return listed(page, items)


@router.get(
    "/attendance-report", name="attendance_get_report", openapi_extra=report_query.openapi_extra
)
async def get_report(
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(report_query)],
    period: Annotated[Period, Depends(period_of(REPORT_DAYS))],
    now: Now,
) -> ListResponse[AttendanceReportItem]:
    """The days of everyone in reach who was employed on any of them, added up. Minutes only: what
    they are worth is payroll's."""
    page, items = await report(session, access.scope, query, period, now)
    return listed(page, items)
