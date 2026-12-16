"""Who works which schedule: `/api/v1/schedule-assignments` (D-103)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.attendance.repositories.specs import SCHEDULE_ASSIGNMENT_SPEC
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageSchedules,
    CanView,
)
from app.modules.attendance.schemas.assignments import (
    ScheduleAssignmentCreate,
    ScheduleAssignmentList,
    ScheduleAssignmentRead,
    ScheduleAssignmentUpdate,
)
from app.modules.attendance.services.assignment_views import AssignmentViews
from app.modules.attendance.services.schedule_assignments import ScheduleAssignmentService
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/schedule-assignments", tags=TAGS)
list_query = ListQueryDependency(SCHEDULE_ASSIGNMENT_SPEC)
ITEM = "/{assignment_id}"


@router.get("", name="attendance_list_schedule_assignments", openapi_extra=list_query.openapi_extra)
async def list_schedule_assignments(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ScheduleAssignmentRead]:
    """Of the employees in reach, the latest first. `last_day` is later than any date for one given
    for good, so those of a day are `starts_on__lte` and `last_day__gte` that day."""
    page = await ScheduleAssignmentService(session, access).page(query)
    views = AssignmentViews(session, access.organization_id)
    return listed(page, await views.schedules(page.items))


@router.post(
    "",
    name="attendance_assign_schedule",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def assign_schedule(
    payload: ScheduleAssignmentCreate, session: DbSession, access: CanManageSchedules
) -> ScheduleAssignmentList:
    """In place of the schedule each of them had on those days. `409 attendance.later_assignment`
    when it is for good and somebody has one planned for later."""
    given = await ScheduleAssignmentService(session, access).assign(payload)
    views = AssignmentViews(session, access.organization_id)
    return ScheduleAssignmentList(items=await views.schedules(given))


@router.patch(ITEM, name="attendance_update_schedule_assignment", responses=CONFLICT_RESPONSES)
async def update_schedule_assignment(
    assignment_id: uuid.UUID,
    payload: ScheduleAssignmentUpdate,
    session: DbSession,
    access: CanManageSchedules,
) -> ScheduleAssignmentRead:
    """For corrections, and to end it with `ends_on`. `409 attendance.assignment_overlap` while
    they have another schedule on any of its days."""
    service = ScheduleAssignmentService(session, access)
    assignment = await service.update(assignment_id, payload)
    [read] = await AssignmentViews(session, access.organization_id).schedules([assignment])
    return read


@router.delete(
    ITEM, name="attendance_delete_schedule_assignment", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_schedule_assignment(
    assignment_id: uuid.UUID, session: DbSession, access: CanManageSchedules
) -> None:
    """For one given by mistake. The employee then works the week of their work calendar. What it
    replaced doesn't come back."""
    await ScheduleAssignmentService(session, access).delete(assignment_id)
