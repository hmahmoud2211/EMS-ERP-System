"""The organization's shifts: `/api/v1/shifts` (D-103). Whoever may see attendance may read the
list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.attendance.repositories.specs import SHIFT_SPEC
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageSchedules,
    CanView,
)
from app.modules.attendance.schemas.shifts import ShiftCreate, ShiftRead, ShiftUpdate
from app.modules.attendance.services.shifts import ShiftService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/shifts", tags=TAGS)
list_query = ListQueryDependency(SHIFT_SPEC)
ITEM = "/{shift_id}"


@router.get("", name="attendance_list_shifts", openapi_extra=list_query.openapi_extra)
async def list_shifts(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ShiftRead]:
    page = await ShiftService(session, access).page(query)
    return ListResponse[ShiftRead].from_page(page, ShiftRead)


@router.get(ITEM, name="attendance_get_shift")
async def get_shift(shift_id: uuid.UUID, session: DbSession, access: CanView) -> ShiftRead:
    return ShiftRead.model_validate(await ShiftService(session, access).get(shift_id))


@router.post(
    "",
    name="attendance_create_shift",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_shift(
    payload: ShiftCreate,
    session: DbSession,
    access: CanManageSchedules,
    request: Request,
    response: Response,
) -> ShiftRead:
    shift = await ShiftService(session, access).create(payload)
    set_location(request, response, "attendance_get_shift", shift_id=shift.id)
    return ShiftRead.model_validate(shift)


@router.patch(ITEM, name="attendance_update_shift", responses=CONFLICT_RESPONSES)
async def update_shift(
    shift_id: uuid.UUID, payload: ShiftUpdate, session: DbSession, access: CanManageSchedules
) -> ShiftRead:
    """New hours count in every schedule that has the shift: `409 attendance.shifts_overlap` if
    they don't fit in one."""
    return ShiftRead.model_validate(await ShiftService(session, access).update(shift_id, payload))


@router.post(
    f"{ITEM}/actions/activate", name="attendance_activate_shift", responses=CONFLICT_RESPONSES
)
async def activate_shift(
    shift_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageSchedules
) -> ShiftRead:
    service = ShiftService(session, access)
    return ShiftRead.model_validate(await service.activate(shift_id, payload.version))


@router.post(
    f"{ITEM}/actions/deactivate", name="attendance_deactivate_shift", responses=CONFLICT_RESPONSES
)
async def deactivate_shift(
    shift_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageSchedules
) -> ShiftRead:
    """It can't be newly chosen. The schedules and people that have it keep it."""
    service = ShiftService(session, access)
    return ShiftRead.model_validate(await service.deactivate(shift_id, payload.version))


@router.delete(
    ITEM,
    name="attendance_delete_shift",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_shift(shift_id: uuid.UUID, session: DbSession, access: CanManageSchedules) -> None:
    """Only one that no schedule has and nobody was given; otherwise deactivate it."""
    await ShiftService(session, access).delete(shift_id)
