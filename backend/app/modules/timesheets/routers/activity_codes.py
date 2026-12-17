"""What employees can spend their time on: `/api/v1/activity-codes` (D-109). Everybody reads the
list, to fill in their sheets with."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.timesheets.models import ActivityCode
from app.modules.timesheets.repositories.specs import ACTIVITY_SPEC
from app.modules.timesheets.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageActivities,
    Own,
)
from app.modules.timesheets.schemas.activities import (
    ActivityCodeCreate,
    ActivityCodeRead,
    ActivityCodeUpdate,
)
from app.modules.timesheets.services.activities import ActivityCodeService
from app.shared.http import set_location
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/activity-codes", tags=TAGS)
list_query = ListQueryDependency(ACTIVITY_SPEC)
ITEM = "/{activity_code_id}"


@router.get("", name="timesheets_list_activity_codes", openapi_extra=list_query.openapi_extra)
async def list_activity_codes(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ActivityCodeRead]:
    page = await RecordRepository(session, ActivityCode, member.organization_id).page(query)
    return ListResponse[ActivityCodeRead].from_page(page, ActivityCodeRead)


@router.get(ITEM, name="timesheets_get_activity_code")
async def get_activity_code(
    activity_code_id: uuid.UUID, session: DbSession, member: Own
) -> ActivityCodeRead:
    records = RecordRepository(session, ActivityCode, member.organization_id)
    return ActivityCodeRead.model_validate(found(await records.get(activity_code_id)))


@router.post(
    "",
    name="timesheets_create_activity_code",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_activity_code(
    payload: ActivityCodeCreate,
    session: DbSession,
    access: CanManageActivities,
    request: Request,
    response: Response,
) -> ActivityCodeRead:
    activity = await ActivityCodeService(session, access).create(payload)
    set_location(request, response, "timesheets_get_activity_code", activity_code_id=activity.id)
    return ActivityCodeRead.model_validate(activity)


@router.patch(ITEM, name="timesheets_update_activity_code", responses=CONFLICT_RESPONSES)
async def update_activity_code(
    activity_code_id: uuid.UUID,
    payload: ActivityCodeUpdate,
    session: DbSession,
    access: CanManageActivities,
) -> ActivityCodeRead:
    service = ActivityCodeService(session, access)
    return ActivityCodeRead.model_validate(await service.update(activity_code_id, payload))


@router.post(
    f"{ITEM}/actions/activate",
    name="timesheets_activate_activity_code",
    responses=CONFLICT_RESPONSES,
)
async def activate_activity_code(
    activity_code_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageActivities,
) -> ActivityCodeRead:
    service = ActivityCodeService(session, access)
    return ActivityCodeRead.model_validate(
        await service.activate(activity_code_id, payload.version)
    )


@router.post(
    f"{ITEM}/actions/deactivate",
    name="timesheets_deactivate_activity_code",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_activity_code(
    activity_code_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageActivities,
) -> ActivityCodeRead:
    """Nobody can choose it any more. The sheets that have it keep it."""
    service = ActivityCodeService(session, access)
    return ActivityCodeRead.model_validate(
        await service.deactivate(activity_code_id, payload.version)
    )


@router.delete(
    ITEM,
    name="timesheets_delete_activity_code",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_activity_code(
    activity_code_id: uuid.UUID, session: DbSession, access: CanManageActivities
) -> None:
    """Only one that no sheet has; otherwise deactivate it."""
    await ActivityCodeService(session, access).delete(activity_code_id)
