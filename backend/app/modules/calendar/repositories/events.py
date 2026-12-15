"""Queries for calendar events and their attendees. Repositories never commit (Rule §11)."""

import uuid
from collections import defaultdict
from collections.abc import Collection

from sqlalchemy import ColumnElement, Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendar.models import CalendarEvent, EventAttendee
from app.shared.services.query import ListQuery, Page, paginate


class EventRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _events(self) -> Select[CalendarEvent]:
        return select(CalendarEvent).where(CalendarEvent.organization_id == self.organization_id)

    def visible_events(self, visible: ColumnElement[bool]) -> Select[CalendarEvent]:
        return self._events().where(visible)

    async def page(self, visible: ColumnElement[bool], query: ListQuery) -> Page[CalendarEvent]:
        return await paginate(self.session, self.visible_events(visible), query)

    async def event(
        self,
        event_id: uuid.UUID,
        visible: ColumnElement[bool] | None = None,
        *,
        lock: bool = False,
    ) -> CalendarEvent | None:
        statement = self._events().where(CalendarEvent.id == event_id)
        if visible is not None:
            statement = statement.where(visible)
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def attendees(
        self, event_ids: Collection[uuid.UUID], user_id: uuid.UUID | None = None
    ) -> dict[uuid.UUID, list[EventAttendee]]:
        """The people invited to each event, or only `user_id` among them."""
        statement = (
            select(EventAttendee)
            .where(
                EventAttendee.organization_id == self.organization_id,
                EventAttendee.calendar_event_id.in_(event_ids),
            )
            .order_by(EventAttendee.created_at, EventAttendee.user_id)
        )
        if user_id is not None:
            statement = statement.where(EventAttendee.user_id == user_id)
        by_event = defaultdict(list)
        for attendee in (await self.session.execute(statement)).scalars():
            by_event[attendee.calendar_event_id].append(attendee)
        return by_event

    def add(self, *records: CalendarEvent | EventAttendee) -> None:
        self.session.add_all(records)
