"""The people invited to an event (D-093): active staff of the organization, besides its
organizer."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.calendar.enums import AttendeeResponse
from app.modules.calendar.events import (
    INVITED,
    MOVED,
    UNINVITED,
    EventChanged,
    InvitationsChanged,
)
from app.modules.calendar.models import CalendarEvent, EventAttendee
from app.modules.calendar.repositories.events import EventRepository
from app.modules.users.interface import active_internal_user_ids
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.outbox import EventType, emit


@dataclass(frozen=True)
class Invited:
    """Who was invited before the change, who is new, and who no longer is."""

    kept: list[EventAttendee]
    added: list[uuid.UUID]
    removed: list[uuid.UUID]


class Invitations:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, organization_id: uuid.UUID
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.members = Memberships(tuple(registry.membership_queries))
        self.repository = EventRepository(session, organization_id)

    async def replace(self, event: CalendarEvent, user_ids: Sequence[uuid.UUID] | None) -> Invited:
        """The event's list becomes `user_ids`; None leaves it as it is."""
        current = {
            attendee.user_id: attendee
            for attendee in (await self.repository.attendees([event.id])).get(event.id, [])
        }
        if user_ids is None:
            return Invited(list(current.values()), [], [])
        wanted = [each for each in dict.fromkeys(user_ids) if each != event.organizer_user_id]
        added = [user_id for user_id in wanted if user_id not in current]
        await self._check(user_ids, added)
        for user_id in added:
            self.repository.add(
                EventAttendee(
                    organization_id=self.organization_id,
                    calendar_event_id=event.id,
                    user_id=user_id,
                    response=AttendeeResponse.PENDING,
                )
            )
        removed = [user_id for user_id in current if user_id not in wanted]
        for user_id in removed:
            await self.session.delete(current[user_id])
        kept = [each for each in current.values() if each.user_id not in removed]
        return Invited(kept, added, removed)

    async def _check(self, user_ids: Sequence[uuid.UUID], added: Sequence[uuid.UUID]) -> None:
        active = await active_internal_user_ids(self.session, added)
        members = await self.members.members_among(self.session, self.organization_id, active)
        details = [
            field_detail(f"attendee_user_ids.{index}", FieldErrorCode.INVALID_REFERENCE)
            for index, user_id in enumerate(user_ids)
            if user_id in added and user_id not in members
        ]
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)

    async def announce(self, event: CalendarEvent, invited: Invited, *, moved: bool) -> None:
        """Tells the people it concerns, unless the event is already over."""
        if event.ends_at < datetime.now(UTC):
            return
        if invited.added:
            await self._emit_people(event, INVITED, invited.added)
        if invited.removed:
            await self._emit_people(event, UNINVITED, invited.removed)
        if moved and invited.kept:
            await emit(
                self.session,
                MOVED,
                EventChanged(event_id=event.id),
                aggregate_id=event.id,
                organization_id=self.organization_id,
            )

    async def _emit_people(
        self,
        event: CalendarEvent,
        kind: EventType[InvitationsChanged],
        user_ids: list[uuid.UUID],
    ) -> None:
        await emit(
            self.session,
            kind,
            InvitationsChanged(event_id=event.id, user_ids=user_ids),
            aggregate_id=event.id,
            organization_id=self.organization_id,
        )
