"""The kinds of leave an organization has: `/api/v1/leave-types` (D-107). Employees see those they
can ask for with their balances."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.leave.repositories.specs import TYPE_SPEC
from app.modules.leave.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageTypes,
    CanView,
)
from app.modules.leave.schemas.types import LeaveTypeCreate, LeaveTypeRead, LeaveTypeUpdate
from app.modules.leave.services.types import LeaveTypeService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/leave-types", tags=TAGS)
list_query = ListQueryDependency(TYPE_SPEC)
ITEM = "/{leave_type_id}"


@router.get("", name="leave_list_types", openapi_extra=list_query.openapi_extra)
async def list_types(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[LeaveTypeRead]:
    page = await LeaveTypeService(session, access).page(query)
    return ListResponse[LeaveTypeRead].from_page(page, LeaveTypeRead)


@router.get(ITEM, name="leave_get_type")
async def get_type(leave_type_id: uuid.UUID, session: DbSession, access: CanView) -> LeaveTypeRead:
    return LeaveTypeRead.model_validate(await LeaveTypeService(session, access).get(leave_type_id))


@router.post(
    "",
    name="leave_create_type",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_type(
    payload: LeaveTypeCreate,
    session: DbSession,
    access: CanManageTypes,
    request: Request,
    response: Response,
) -> LeaveTypeRead:
    leave_type = await LeaveTypeService(session, access).create(payload)
    set_location(request, response, "leave_get_type", leave_type_id=leave_type.id)
    return LeaveTypeRead.model_validate(leave_type)


@router.patch(ITEM, name="leave_update_type", responses=CONFLICT_RESPONSES)
async def update_type(
    leave_type_id: uuid.UUID, payload: LeaveTypeUpdate, session: DbSession, access: CanManageTypes
) -> LeaveTypeRead:
    """How it counts stays as it is: another way of counting is another type."""
    return LeaveTypeRead.model_validate(
        await LeaveTypeService(session, access).update(leave_type_id, payload)
    )


@router.post(f"{ITEM}/actions/activate", name="leave_activate_type", responses=CONFLICT_RESPONSES)
async def activate_type(
    leave_type_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageTypes
) -> LeaveTypeRead:
    service = LeaveTypeService(session, access)
    return LeaveTypeRead.model_validate(await service.activate(leave_type_id, payload.version))


@router.post(
    f"{ITEM}/actions/deactivate", name="leave_deactivate_type", responses=CONFLICT_RESPONSES
)
async def deactivate_type(
    leave_type_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageTypes
) -> LeaveTypeRead:
    """Nobody can ask for it any more. What was asked for stays, and so do the balances."""
    service = LeaveTypeService(session, access)
    return LeaveTypeRead.model_validate(await service.deactivate(leave_type_id, payload.version))


@router.delete(
    ITEM,
    name="leave_delete_type",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_type(leave_type_id: uuid.UUID, session: DbSession, access: CanManageTypes) -> None:
    """Only one without a policy that nobody has ever had; otherwise deactivate it."""
    await LeaveTypeService(session, access).delete(leave_type_id)
