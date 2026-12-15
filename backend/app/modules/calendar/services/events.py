"""Calendar events (D-093): planning, changing, cancelling, and answering them.

Every change locks the event first, so an answer never crosses a change of its time. An event is
cancelled, never deleted: the people who planned for it still find it.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext, Grant
from app.modules.calendar.enums import AttendeeResponse, EventStatus, EventVisibility
from app.modules.calendar.events import CANCELLED, EventChanged
from app.modules.calendar.exceptions import CalendarError, calendar_error
from app.modules.calendar.models import CalendarEvent
from app.modules.calendar.repositories.events import EventRepository
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.schemas.events import EventAnswer, EventCreate, EventUpdate
from app.modules.calendar.services.access import EventAccess
from app.modules.calendar.services.event_times import TIME_FIELDS, event_times
from app.modules.calendar.services.invitations import Invitations
from app.modules.organizations.interface import Department, find_all
from app.shared.registries import ModuleRegistry
from app.shared.schemas.base import ActionRequest
from app.shared.services.outbox import emit
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import ReferenceCheck, apply, found
from app.shared.services.versioning import ensure_version


class EventService:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: AccessContext
    ) -> None:
        self.session = session
        self.caller = caller
        self.organization_id = caller.organization_id
        self.access = EventAccess(session, registry, caller)
        self.repository = EventRepository(session, caller.organization_id)
        self.invitations = Invitations(session, registry, caller.organization_id)

    async def page(self, query: ListQuery) -> Page[CalendarEvent]:
        return await self.repository.page(await self.access.visible(), query)

    async def get(self, event_id: uuid.UUID) -> CalendarEvent:
        return found(await self.repository.event(event_id, await self.access.visible()))

    async def create(self, payload: EventCreate) -> CalendarEvent:
        values = payload.model_dump(exclude={"attendee_user_ids", *TIME_FIELDS})
        await self._check_audience(self.caller.grant, values)
        times = await self._times(payload.model_dump(include=set(TIME_FIELDS)))
        event = CalendarEvent(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            organizer_user_id=self.caller.principal.user_id,
            status=EventStatus.SCHEDULED,
            **values,
            **times,
        )
        self.repository.add(event)
        await self.session.flush()  # Before its attendees, who refer to it.
        invited = await self.invitations.replace(event, payload.attendee_user_ids)
        await self.invitations.announce(event, invited, moved=False)
        return await self._committed(event)

    async def update(self, event_id: uuid.UUID, payload: EventUpdate) -> CalendarEvent:
        event, grant = await self._to_change(event_id, payload.version)
        changes = payload.changes()
        changes.pop("attendee_user_ids", None)
        audience = _audience(event, changes)
        if any(getattr(event, name) != value for name, value in audience.items()):
            await self._check_audience(grant, audience)
        sent = {name: changes.pop(name) for name in TIME_FIELDS & changes.keys()}
        times = await self._times(_merged_times(event, sent)) if sent else {}
        rescheduled = any(getattr(event, name) != value for name, value in times.items())
        moved = rescheduled or changes.get("location", event.location) != event.location
        apply(event, changes | audience | times)
        invited = await self.invitations.replace(event, payload.attendee_user_ids)
        if rescheduled:
            for attendee in invited.kept:
                attendee.response, attendee.responded_at = AttendeeResponse.PENDING, None
        # Its attendees are child rows: touching the event bumps its version as well.
        event.updated_at = datetime.now(UTC)
        await self.invitations.announce(event, invited, moved=moved)
        return await self._committed(event)

    async def cancel(self, event_id: uuid.UUID, payload: ActionRequest) -> CalendarEvent:
        event, _ = await self._to_change(event_id, payload.version)
        _ensure_ahead(event)
        event.status = EventStatus.CANCELLED
        await emit(
            self.session,
            CANCELLED,
            EventChanged(event_id=event.id),
            aggregate_id=event.id,
            organization_id=self.organization_id,
        )
        return await self._committed(event)

    async def answer(self, event_id: uuid.UUID, payload: EventAnswer) -> CalendarEvent:
        """The caller's own answer to an invitation, until the event ends."""
        visible = await self.access.visible()
        event = found(await self.repository.event(event_id, visible, lock=True))
        user_id = self.caller.principal.user_id
        mine = (await self.repository.attendees([event.id], user_id)).get(event.id)
        if not mine:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        _ensure_scheduled(event)
        _ensure_ahead(event)
        mine[0].response, mine[0].responded_at = payload.response, datetime.now(UTC)
        await self.session.commit()
        return event

    async def _to_change(self, event_id: uuid.UUID, version: int) -> tuple[CalendarEvent, Grant]:
        """Locked, and still at the version the caller read. `403` for one the caller sees but
        may not change."""
        event = found(await self.repository.event(event_id, await self.access.visible(), lock=True))
        grant = await self.access.authority(event)
        if grant is None:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        ensure_version(event.version, version)
        _ensure_scheduled(event)
        return event, grant

    async def _check_audience(self, grant: Grant, values: dict[str, Any]) -> None:
        """A department's event names an active department; the grant reaches the audience."""
        visibility = EventVisibility(values["visibility"])
        department_id: uuid.UUID | None = values["department_id"]
        if (visibility is EventVisibility.DEPARTMENT) != (department_id is not None):
            missing = department_id is None
            code = FieldErrorCode.REQUIRED if missing else FieldErrorCode.INVALID_CHOICE
            raise AppError(
                ErrorCode.VALIDATION_ERROR, details=[field_detail("department_id", code)]
            )
        if department_id is not None:
            references = ReferenceCheck()
            departments = await find_all(
                self.session, self.organization_id, Department, [department_id]
            )
            references.check("department_id", departments.get(department_id))
            references.raise_if_any()
        if not await self.access.covers(grant, visibility, department_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def _times(self, values: dict[str, Any]) -> dict[str, Any]:
        calendars = WorkCalendarRepository(self.session, self.organization_id)
        return event_times(values, await calendars.organization_timezone()).values()

    async def _committed(self, event: CalendarEvent) -> CalendarEvent:
        await self.session.commit()
        await self.session.refresh(event)
        return event


def _audience(event: CalendarEvent, changes: dict[str, Any]) -> dict[str, Any]:
    """Whom the changed event is for. One that stops being a department's drops the department,
    unless the request names one, which is then refused."""
    visibility = changes.get("visibility", event.visibility)
    of_department = visibility == EventVisibility.DEPARTMENT
    former = event.department_id if of_department or "visibility" not in changes else None
    return {"visibility": visibility, "department_id": changes.get("department_id", former)}


def _merged_times(event: CalendarEvent, sent: dict[str, Any]) -> dict[str, Any]:
    """What was sent, over the event's own times of the same kind."""
    all_day = sent.get("all_day", event.all_day)
    kind = ("starts_on", "ends_on") if all_day else ("starts_at", "ends_at")
    own = {name: getattr(event, name) for name in kind} if all_day == event.all_day else {}
    return {**own, **sent, "all_day": all_day}


def _ensure_scheduled(event: CalendarEvent) -> None:
    if event.status != EventStatus.SCHEDULED:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)


def _ensure_ahead(event: CalendarEvent) -> None:
    if event.ends_at < datetime.now(UTC):
        raise calendar_error(CalendarError.EVENT_OVER)
