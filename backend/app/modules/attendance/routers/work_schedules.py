"""The organization's work schedules: `/api/v1/work-schedules` (D-103). Whoever may see attendance
may read them."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.attendance.repositories.specs import WORK_SCHEDULE_SPEC
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageSchedules,
    CanView,
)
from app.modules.attendance.schemas.work_schedules import (
    WorkScheduleCreate,
    WorkScheduleListItem,
    WorkScheduleRead,
    WorkScheduleUpdate,
)
from app.modules.attendance.services.work_schedules import WorkScheduleService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/work-schedules", tags=TAGS)
list_query = ListQueryDependency(WORK_SCHEDULE_SPEC)
ITEM = "/{work_schedule_id}"


@router.get("", name="attendance_list_work_schedules", openapi_extra=list_query.openapi_extra)
async def list_work_schedules(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[WorkScheduleListItem]:
    page = await WorkScheduleService(session, access).page(query)
    return ListResponse[WorkScheduleListItem].from_page(page, WorkScheduleListItem)


@router.get(ITEM, name="attendance_get_work_schedule")
async def get_work_schedule(
    work_schedule_id: uuid.UUID, session: DbSession, access: CanView
) -> WorkScheduleRead:
    service = WorkScheduleService(session, access)
    return await service.read(await service.get(work_schedule_id))


@router.post(
    "",
    name="attendance_create_work_schedule",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_work_schedule(
    payload: WorkScheduleCreate,
    session: DbSession,
    access: CanManageSchedules,
    request: Request,
    response: Response,
) -> WorkScheduleRead:
    service = WorkScheduleService(session, access)
    schedule = await service.create(payload)
    set_location(request, response, "attendance_get_work_schedule", work_schedule_id=schedule.id)
    return await service.read(schedule)


@router.patch(ITEM, name="attendance_update_work_schedule", responses=CONFLICT_RESPONSES)
async def update_work_schedule(
    work_schedule_id: uuid.UUID,
    payload: WorkScheduleUpdate,
    session: DbSession,
    access: CanManageSchedules,
) -> WorkScheduleRead:
    """It changes for everyone who has it. For a change from a given day, make another schedule and
    give them that one from then."""
    service = WorkScheduleService(session, access)
    return await service.read(await service.update(work_schedule_id, payload))


@router.post(
    f"{ITEM}/actions/activate",
    name="attendance_activate_work_schedule",
    responses=CONFLICT_RESPONSES,
)
async def activate_work_schedule(
    work_schedule_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSchedules,
) -> WorkScheduleRead:
    service = WorkScheduleService(session, access)
    return await service.read(await service.activate(work_schedule_id, payload.version))


@router.post(
    f"{ITEM}/actions/deactivate",
    name="attendance_deactivate_work_schedule",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_work_schedule(
    work_schedule_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSchedules,
) -> WorkScheduleRead:
    """It can't be newly given to anybody. Whoever has it keeps it."""
    service = WorkScheduleService(session, access)
    return await service.read(await service.deactivate(work_schedule_id, payload.version))


@router.delete(
    ITEM,
    name="attendance_delete_work_schedule",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_work_schedule(
    work_schedule_id: uuid.UUID, session: DbSession, access: CanManageSchedules
) -> None:
    """Only one that nobody was given; otherwise deactivate it."""
    await WorkScheduleService(session, access).delete(work_schedule_id)
