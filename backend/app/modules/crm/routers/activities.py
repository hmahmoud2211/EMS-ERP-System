"""Calls, meetings, and follow-ups: `/crm-activities` (D-122).

Whoever sees the customer, the lead, or the opportunity reads what was said and planned with it, and
so does whoever does the activity. Changing one needs `crm.activities.manage` over that person.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.crm.repositories.specs import ACTIVITY_SPEC
from app.modules.crm.routers.common import CONFLICT_RESPONSES, TAGS, ActivityDesk, ViewDesk
from app.modules.crm.schemas.activities import (
    ActivityComplete,
    ActivityCreate,
    ActivityRead,
    ActivityUpdate,
)
from app.modules.crm.services.activities import ActivityService
from app.modules.crm.services.activity_views import ActivityViews
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/crm-activities", tags=TAGS)
list_query = ListQueryDependency(ACTIVITY_SPEC)
ITEM = "/{activity_id}"


@router.get("", name="crm_list_activities", openapi_extra=list_query.openapi_extra)
async def list_activities(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ActivityRead]:
    page = await desk.activities.page(query)
    return listed(page, await ActivityViews(desk).items(page.items))


@router.post("", name="crm_create_activity", status_code=status.HTTP_201_CREATED)
async def create_activity(
    payload: ActivityCreate, desk: ActivityDesk, request: Request, response: Response
) -> ActivityRead:
    """Names one of `customer_id`, `lead_id`, and `opportunity_id`."""
    activity = await ActivityService(desk).create(payload)
    set_location(request, response, "crm_get_activity", activity_id=activity.id)
    return await ActivityViews(desk).read(activity)


@router.get(ITEM, name="crm_get_activity")
async def get_activity(activity_id: uuid.UUID, desk: ViewDesk) -> ActivityRead:
    return await ActivityViews(desk).read(await desk.activities.to_read(activity_id))


@router.patch(ITEM, name="crm_update_activity", responses=CONFLICT_RESPONSES)
async def update_activity(
    activity_id: uuid.UUID, payload: ActivityUpdate, desk: ActivityDesk
) -> ActivityRead:
    return await ActivityViews(desk).read(await ActivityService(desk).update(activity_id, payload))


@router.delete(ITEM, name="crm_delete_activity", status_code=status.HTTP_204_NO_CONTENT)
async def delete_activity(activity_id: uuid.UUID, desk: ActivityDesk) -> None:
    """One that was cancelled, or entered by mistake."""
    await ActivityService(desk).delete(activity_id)


@router.post(f"{ITEM}/actions/complete", name="crm_complete_activity", responses=CONFLICT_RESPONSES)
async def complete_activity(
    activity_id: uuid.UUID, payload: ActivityComplete, desk: ActivityDesk
) -> ActivityRead:
    activity = await ActivityService(desk).complete(activity_id, payload)
    return await ActivityViews(desk).read(activity)


@router.post(f"{ITEM}/actions/reopen", name="crm_reopen_activity", responses=CONFLICT_RESPONSES)
async def reopen_activity(
    activity_id: uuid.UUID, payload: ActionRequest, desk: ActivityDesk
) -> ActivityRead:
    activity = await ActivityService(desk).reopen(activity_id, payload.version)
    return await ActivityViews(desk).read(activity)
