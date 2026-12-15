"""Builds the read models of events, with a fixed number of queries per page (D-093)."""

from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.calendar.enums import (
    AttendeeResponse,
    CalendarEventType,
    EventStatus,
    EventVisibility,
)
from app.modules.calendar.models import CalendarEvent
from app.modules.calendar.repositories.events import EventRepository
from app.modules.calendar.schemas.events import AttendeeRead, EventListItem, EventRead
from app.modules.calendar.services.access import EventAccess
from app.modules.organizations.interface import Department, DepartmentSummary, find_all
from app.modules.users.interface import user_summaries
from app.shared.registries import ModuleRegistry


class EventViews:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: AccessContext
    ) -> None:
        self.session = session
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.access = EventAccess(session, registry, caller)
        self.repository = EventRepository(session, caller.organization_id)

    async def list_items(self, events: Collection[CalendarEvent]) -> list[EventListItem]:
        mine = await self.repository.attendees([each.id for each in events], self.user_id)
        organizers = await user_summaries(self.session, {each.organizer_user_id for each in events})
        department_ids = {each.department_id for each in events if each.department_id is not None}
        departments = await find_all(self.session, self.organization_id, Department, department_ids)
        items = []
        for event in events:
            department = departments.get(event.department_id) if event.department_id else None
            answers = mine.get(event.id)
            items.append(
                EventListItem(
                    id=event.id,
                    title=event.title,
                    location=event.location,
                    event_type=CalendarEventType(event.event_type),
                    visibility=EventVisibility(event.visibility),
                    department=DepartmentSummary.model_validate(department) if department else None,
                    organizer=organizers.get(event.organizer_user_id),
                    status=EventStatus(event.status),
                    all_day=event.all_day,
                    starts_at=event.starts_at,
                    ends_at=event.ends_at,
                    starts_on=event.starts_on,
                    ends_on=event.ends_on,
                    my_response=AttendeeResponse(answers[0].response) if answers else None,
                    version=event.version,
                    created_at=event.created_at,
                    updated_at=event.updated_at,
                )
            )
        return items

    async def read(self, event: CalendarEvent) -> EventRead:
        [item] = await self.list_items([event])
        attendees = (await self.repository.attendees([event.id])).get(event.id, [])
        people = await user_summaries(self.session, {each.user_id for each in attendees})
        open_to_change = event.status == EventStatus.SCHEDULED
        return EventRead(
            **item.model_dump(),
            description=event.description,
            remind_minutes_before=event.remind_minutes_before,
            attendees=[
                AttendeeRead(
                    user=people.get(each.user_id),
                    response=AttendeeResponse(each.response),
                    responded_at=each.responded_at,
                )
                for each in attendees
            ],
            can_update=open_to_change and await self.access.authority(event) is not None,
        )
