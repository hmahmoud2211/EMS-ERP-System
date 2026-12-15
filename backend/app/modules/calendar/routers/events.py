"""Events: `/calendar-events` (D-093). `services/access` says who sees and changes which."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.core.permissions import AccessContext
from app.modules.calendar.repositories.specs import EVENT_SPEC
from app.modules.calendar.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateEvents,
    CanView,
)
from app.modules.calendar.schemas.events import (
    EventAnswer,
    EventCreate,
    EventListItem,
    EventRead,
    EventUpdate,
)
from app.modules.calendar.services.event_views import EventViews
from app.modules.calendar.services.events import EventService
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/calendar-events", tags=TAGS)
list_query = ListQueryDependency(EVENT_SPEC)
ITEM = "/{event_id}"


def _service(session: DbSession, access: AccessContext, request: Request) -> EventService:
    return EventService(session, get_registry(request.app), access)


def _views(session: DbSession, access: AccessContext, request: Request) -> EventViews:
    return EventViews(session, get_registry(request.app), access)


@router.get("", name="calendar_list_events", openapi_extra=list_query.openapi_extra)
async def list_events(
    session: DbSession,
    access: CanView,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[EventListItem]:
    """A month is `ends_at__gte=<its start>&starts_at__lt=<its end>`: events that begin before it
    or end after it are in it too."""
    page = await _service(session, access, request).page(query)
    return listed(page, await _views(session, access, request).list_items(page.items))


@router.post(
    "",
    name="calendar_create_event",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_event(
    payload: EventCreate, session: DbSession, access: CanCreateEvents, request: Request
) -> EventRead:
    """The caller organizes it. `403` for an audience beyond the scope of their permission."""
    event = await _service(session, access, request).create(payload)
    return await _views(session, access, request).read(event)


@router.get(ITEM, name="calendar_get_event")
async def get_event(
    event_id: uuid.UUID, session: DbSession, access: CanView, request: Request
) -> EventRead:
    event = await _service(session, access, request).get(event_id)
    return await _views(session, access, request).read(event)


@router.patch(ITEM, name="calendar_update_event", responses=CONFLICT_RESPONSES)
async def update_event(
    event_id: uuid.UUID, payload: EventUpdate, session: DbSession, access: CanView, request: Request
) -> EventRead:
    """The organizer, or whoever manages the events of its audience."""
    event = await _service(session, access, request).update(event_id, payload)
    return await _views(session, access, request).read(event)


@router.post(f"{ITEM}/actions/cancel", name="calendar_cancel_event", responses=CONFLICT_RESPONSES)
async def cancel_event(
    event_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanView,
    request: Request,
) -> EventRead:
    """For good: an event planned again is a new one."""
    event = await _service(session, access, request).cancel(event_id, payload)
    return await _views(session, access, request).read(event)


@router.post(
    f"{ITEM}/actions/respond", name="calendar_respond_to_event", responses=CONFLICT_RESPONSES
)
async def respond_to_event(
    event_id: uuid.UUID, payload: EventAnswer, session: DbSession, access: CanView, request: Request
) -> EventRead:
    """The caller's own answer, which they may change until the event ends."""
    event = await _service(session, access, request).answer(event_id, payload)
    return await _views(session, access, request).read(event)
