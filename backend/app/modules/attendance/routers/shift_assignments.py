"""Another shift, or a day off, for some days: `/api/v1/shift-assignments` (D-103)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.attendance.repositories.specs import SHIFT_ASSIGNMENT_SPEC
from app.modules.attendance.routers.common import TAGS, CanManageSchedules, CanView
from app.modules.attendance.schemas.assignments import (
    ShiftAssignmentCreate,
    ShiftAssignmentList,
    ShiftAssignmentRead,
)
from app.modules.attendance.services.assignment_views import AssignmentViews
from app.modules.attendance.services.shift_assignments import ShiftAssignmentService
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/shift-assignments", tags=TAGS)
list_query = ListQueryDependency(SHIFT_ASSIGNMENT_SPEC)
ITEM = "/{assignment_id}"


@router.get("", name="attendance_list_shift_assignments", openapi_extra=list_query.openapi_extra)
async def list_shift_assignments(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ShiftAssignmentRead]:
    """Of the employees in reach, the latest first. `shift_id__isnull=true` gives the days off."""
    page = await ShiftAssignmentService(session, access).page(query)
    views = AssignmentViews(session, access.organization_id)
    return listed(page, await views.shifts(page.items))


@router.post("", name="attendance_assign_shift", status_code=status.HTTP_201_CREATED)
async def assign_shift(
    payload: ShiftAssignmentCreate, session: DbSession, access: CanManageSchedules
) -> ShiftAssignmentList:
    """To cover for somebody, swap days, or work on a holiday. To change one, give another."""
    given = await ShiftAssignmentService(session, access).assign(payload)
    views = AssignmentViews(session, access.organization_id)
    return ShiftAssignmentList(items=await views.shifts(given))


@router.delete(
    ITEM, name="attendance_delete_shift_assignment", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_shift_assignment(
    assignment_id: uuid.UUID, session: DbSession, access: CanManageSchedules
) -> None:
    """The employee then works their schedule on those days."""
    await ShiftAssignmentService(session, access).delete(assignment_id)
