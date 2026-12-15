"""Work calendars: `/work-calendars` (D-093)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.calendar.repositories.specs import WORK_CALENDAR_SPEC
from app.modules.calendar.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageCalendars,
    CanView,
)
from app.modules.calendar.schemas.work_calendars import (
    WorkCalendarCreate,
    WorkCalendarRead,
    WorkCalendarUpdate,
)
from app.modules.calendar.services.calendar_views import WorkCalendarViews
from app.modules.calendar.services.work_calendars import WorkCalendarService
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/work-calendars", tags=TAGS)
list_query = ListQueryDependency(WORK_CALENDAR_SPEC)
ITEM = "/{work_calendar_id}"


@router.get("", name="calendar_list_work_calendars", openapi_extra=list_query.openapi_extra)
async def list_work_calendars(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[WorkCalendarRead]:
    page = await WorkCalendarService(session, access).page(query)
    return listed(
        page, await WorkCalendarViews(session, access.organization_id).list_items(page.items)
    )


@router.post(
    "",
    name="calendar_create_work_calendar",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_work_calendar(
    payload: WorkCalendarCreate, session: DbSession, access: CanManageCalendars
) -> WorkCalendarRead:
    calendar = await WorkCalendarService(session, access).create(payload)
    return await WorkCalendarViews(session, access.organization_id).read(calendar)


@router.get(ITEM, name="calendar_get_work_calendar")
async def get_work_calendar(
    work_calendar_id: uuid.UUID, session: DbSession, access: CanView
) -> WorkCalendarRead:
    calendar = await WorkCalendarService(session, access).get(work_calendar_id)
    return await WorkCalendarViews(session, access.organization_id).read(calendar)


@router.patch(ITEM, name="calendar_update_work_calendar", responses=CONFLICT_RESPONSES)
async def update_work_calendar(
    work_calendar_id: uuid.UUID,
    payload: WorkCalendarUpdate,
    session: DbSession,
    access: CanManageCalendars,
) -> WorkCalendarRead:
    calendar = await WorkCalendarService(session, access).update(work_calendar_id, payload)
    return await WorkCalendarViews(session, access.organization_id).read(calendar)


@router.post(
    f"{ITEM}/actions/make-default",
    name="calendar_make_default_work_calendar",
    responses=CONFLICT_RESPONSES,
)
async def make_default_work_calendar(
    work_calendar_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageCalendars,
) -> WorkCalendarRead:
    """In place of the organization's current default."""
    calendar = await WorkCalendarService(session, access).make_default(work_calendar_id, payload)
    return await WorkCalendarViews(session, access.organization_id).read(calendar)


@router.delete(
    ITEM,
    name="calendar_delete_work_calendar",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_work_calendar(
    work_calendar_id: uuid.UUID, session: DbSession, access: CanManageCalendars
) -> None:
    """With its holidays. Never the default one: `409 calendar.default_calendar`."""
    await WorkCalendarService(session, access).delete(work_calendar_id)
