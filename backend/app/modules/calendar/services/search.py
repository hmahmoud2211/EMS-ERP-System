"""Calendar events in global search (D-094): by title or place, the ones the caller sees."""

from collections.abc import Sequence
from typing import Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.calendar.models import CalendarEvent
from app.modules.calendar.models.events import EVENT_TYPE
from app.modules.calendar.permissions import VIEW
from app.modules.calendar.repositories.events import EventRepository
from app.modules.calendar.services.access import EventAccess
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _seen(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[CalendarEvent] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    visible = await EventAccess(session, registry, caller).visible()
    return EventRepository(session, caller.organization_id).visible_events(visible)


async def _describe(_: AsyncSession, events: Sequence[CalendarEvent]) -> list[Found]:
    """A weekly meeting has one title on many days, so each is shown with its own."""
    return [Found.plain(event.title, event.location, event.starts_at) for event in events]


EVENTS: Final = SearchSource(
    EVENT_TYPE,
    "/calendar/{id}",
    CalendarEvent.id,
    CalendarEvent.search_text,
    _seen,
    _describe,
)
