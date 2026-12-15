"""What the module tells whom (D-091, D-093): the people invited to an event, and before it starts
also its organizer.

The app's texts name the event by its title and date, which its recipient may see in the calendar;
email and push carry neither. A notice that is out of date by the time it is dispatched, such as
an invitation to an event cancelled meanwhile, tells nobody.
"""

import uuid
from collections.abc import Callable, Collection
from datetime import UTC, datetime
from typing import Any, Final
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendar.enums import AttendeeResponse, EventStatus
from app.modules.calendar.events import (
    CANCELLED,
    COMING_UP,
    INVITED,
    MOVED,
    UNINVITED,
    EventChanged,
    EventComingUp,
    InvitationsChanged,
)
from app.modules.calendar.models import EVENT_TYPE, CalendarEvent
from app.modules.calendar.repositories.events import EventRepository
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.shared.services.notification_types import (
    NotificationMessage,
    NotificationType,
    Priority,
)
from app.shared.services.outbox import Event

LINK: Final = "/calendar/{id}"


async def _tell[PayloadT: BaseModel](
    session: AsyncSession,
    event: Event[PayloadT],
    event_id: uuid.UUID,
    recipients: Callable[[CalendarEvent, set[uuid.UUID]], Collection[uuid.UUID]],
    *,
    status: EventStatus = EventStatus.SCHEDULED,
) -> NotificationMessage | None:
    """`recipients` gets the event and whoever is invited to it now and hasn't declined."""
    if event.organization_id is None:
        return None
    repository = EventRepository(session, event.organization_id)
    planned = await repository.event(event_id)
    if planned is None or planned.status != status or planned.ends_at < datetime.now(UTC):
        return None
    attendees = (await repository.attendees([event_id])).get(event_id, [])
    going = {each.user_id for each in attendees if each.response != AttendeeResponse.DECLINED}
    return NotificationMessage(
        recipient_user_ids=frozenset(recipients(planned, going)),
        entity_type=EVENT_TYPE,
        entity_id=planned.id,
        params={"title": planned.title, "date": await _date(session, planned)},
    )


async def _date(session: AsyncSession, event: CalendarEvent) -> str:
    """Its first day, in the organization's time zone."""
    if event.starts_on is not None:
        return event.starts_on.isoformat()
    calendars = WorkCalendarRepository(session, event.organization_id)
    zone = ZoneInfo(await calendars.organization_timezone())
    return event.starts_at.astimezone(zone).date().isoformat()


async def invited(
    session: AsyncSession, event: Event[InvitationsChanged]
) -> NotificationMessage | None:
    asked = set(event.payload.user_ids)
    return await _tell(session, event, event.payload.event_id, lambda _, going: going & asked)


async def uninvited(
    session: AsyncSession, event: Event[InvitationsChanged]
) -> NotificationMessage | None:
    """Unless they were invited again meanwhile."""
    asked = set(event.payload.user_ids)
    return await _tell(session, event, event.payload.event_id, lambda _, going: asked - going)


async def moved(session: AsyncSession, event: Event[EventChanged]) -> NotificationMessage | None:
    return await _tell(session, event, event.payload.event_id, lambda _, going: going)


async def cancelled(
    session: AsyncSession, event: Event[EventChanged]
) -> NotificationMessage | None:
    return await _tell(
        session,
        event,
        event.payload.event_id,
        lambda _, going: going,
        status=EventStatus.CANCELLED,
    )


async def coming_up(
    session: AsyncSession, event: Event[EventComingUp]
) -> NotificationMessage | None:
    """Nobody, once the event has moved: its new time has a reminder of its own."""

    def everyone(planned: CalendarEvent, going: set[uuid.UUID]) -> set[uuid.UUID]:
        if planned.starts_at != event.payload.starts_at:
            return set()
        return going | {planned.organizer_user_id}

    return await _tell(session, event, event.payload.event_id, everyone)


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType("calendar.invited", INVITED, invited, link=LINK),
    # The calendar, since the event may no longer be theirs to open.
    NotificationType("calendar.uninvited", UNINVITED, uninvited, link="/calendar"),
    NotificationType("calendar.moved", MOVED, moved, link=LINK, priority=Priority.HIGH),
    NotificationType("calendar.cancelled", CANCELLED, cancelled, link=LINK, priority=Priority.HIGH),
    # Due within minutes, so by push rather than email unless somebody turns that on.
    NotificationType(
        "calendar.coming_up", COMING_UP, coming_up, link=LINK, priority=Priority.HIGH, email=False
    ),
)
