"""What somebody is to work, day by day (D-103): `/api/v1/work-days` for an employee in reach, and
`/api/v1/me/work-days` for one's own, which needs no permission (PERMISSIONS §6.2)."""

import uuid
from typing import Annotated, Final

from fastapi import APIRouter, Depends, Query

from app.core.database import DbSession
from app.modules.attendance.routers.common import TAGS, CanView, Own
from app.modules.attendance.schemas.work_days import EmployeeWorkDays
from app.modules.attendance.services.plans import work_days
from app.modules.employees.interface import own_employee_id
from app.shared.schemas.period import Period, period_of
from app.shared.services.records import found
from app.shared.services.scope import DataScope, OrgScope, Reach

router = APIRouter(tags=TAGS)
MAX_DAYS: Final = 92
Days = Annotated[Period, Depends(period_of(MAX_DAYS))]


@router.get("/work-days", name="attendance_list_work_days")
async def list_work_days(
    session: DbSession,
    access: CanView,
    period: Days,
    employee_id: Annotated[uuid.UUID, Query(description="Whose days")],
) -> EmployeeWorkDays:
    """What they are given for a day comes first, then their schedule, then the work calendar of
    their branch."""
    return await work_days(session, access.scope, employee_id, period)


@router.get("/me/work-days", name="attendance_list_own_work_days")
async def list_own_work_days(session: DbSession, member: Own, period: Days) -> EmployeeWorkDays:
    """`404` for a member of the organization who is no employee there."""
    employee_id = found(await own_employee_id(session, member))
    reach = Reach(employee_ids=frozenset({employee_id}))
    scope = OrgScope(member.organization_id, DataScope.OWN, reach)
    return await work_days(session, scope, employee_id, period)
