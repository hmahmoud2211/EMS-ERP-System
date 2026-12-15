"""Test support for the calendar: one organization's calendars and events, made directly (D-093).

Records are as the services would leave them, so a test of one endpoint doesn't depend on others.
The organization is in Cairo, like every synthetic one. Everything is synthetic, holidays included.
"""

import uuid
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals.tests.support import Person, Staff
from app.modules.calendar.enums import (
    AttendeeResponse,
    CalendarEventType,
    EventStatus,
    EventVisibility,
)
from app.modules.calendar.models import (
    CalendarEvent,
    EventAttendee,
    PublicHoliday,
    WorkCalendar,
    WorkCalendarBranch,
    WorkCalendarDay,
)
from app.modules.organizations.interface import Department
from app.shared.models.outbox import OutboxEvent
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import Reach
from tests.support.access import Caller, GrantTable

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings"),
    *("approvals", "notifications", "calendar"),
)
EVENTS: Final = "/api/v1/calendar-events"
CALENDARS: Final = "/api/v1/work-calendars"
DAYS: Final = "/api/v1/calendar-days"
# A synthetic working week, Sunday to Thursday.
WEEK: Final = (7, 1, 2, 3, 4)
NINE, FIVE = time(9), time(17)


def switched_on(registry: ModuleRegistry) -> None:
    """The modules' flags start off until Phase 2 passes its gate."""
    for module_id in ("approvals", "notifications", "calendar"):
        flag = FeatureFlagDefinition(f"module.{module_id}", default=True)
        registry.feature_flags[flag.key] = flag


def ahead(days: int = 7, hour: int = 10) -> datetime:
    """A whole hour, in UTC, some days from now: negative ones are over."""
    day = datetime.now(UTC).date() + timedelta(days=days)
    return datetime.combine(day, time(hour), tzinfo=UTC)


def hours(weekdays: Iterable[int] = WEEK, start: str = "09:00", end: str = "17:00") -> list[Any]:
    """A request's `days`."""
    return [{"weekday": each, "start_time": start, "end_time": end} for each in weekdays]


@dataclass
class Agenda:
    session: AsyncSession
    staff: Staff
    grants: GrantTable
    _sequence: int = field(default=0)

    @property
    def records(self) -> AccessRecords:
        return self.staff.records

    @property
    def organization_id(self) -> uuid.UUID:
        return self.staff.records.organization_id

    async def person(self, **options: Any) -> Person:
        """Committed, as a request that fails rolls back what was only flushed."""
        person = await self.staff.person(**options)
        await self.session.commit()
        return person

    async def people(self, count: int) -> list[Person]:
        return [await self.person() for _ in range(count)]

    def caller(self, person: Person, *codes: str, **grant: Any) -> Caller:
        """The person as an API caller, holding the codes over the whole organization, unless
        `grant` says otherwise."""
        self.grants.grant(person.user_id, self.organization_id, *codes, **grant)
        return Caller(person.user_id, self.organization_id)

    async def department_reach(self, department_id: uuid.UUID) -> Reach:
        department = await self.session.get_one(Department, department_id)
        return Reach(department_paths=frozenset({department.path}))

    async def branch(self, **values: Any) -> uuid.UUID:
        branch = await self.staff.factories.branches.create(
            self.session, organization_id=self.organization_id, **values
        )
        await self.session.commit()
        return branch.id

    async def work_calendar(
        self,
        weekdays: Collection[int] = WEEK,
        *,
        start_time: time = NINE,
        end_time: time = FIVE,
        branches: Collection[uuid.UUID] = (),
        **values: Any,
    ) -> uuid.UUID:
        """Not the default unless `is_default` says so."""
        self._sequence += 1
        defaults: dict[str, Any] = {"name_en": f"Synthetic calendar {self._sequence:03d}"}
        calendar = WorkCalendar(
            id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values)
        )
        self.session.add(calendar)
        await self.session.flush()
        keys = {"organization_id": self.organization_id, "work_calendar_id": calendar.id}
        self.session.add_all(
            WorkCalendarDay(weekday=day, start_time=start_time, end_time=end_time, **keys)
            for day in weekdays
        )
        self.session.add_all(WorkCalendarBranch(branch_id=each, **keys) for each in branches)
        await self.session.commit()
        return calendar.id

    async def holiday(
        self, calendar_id: uuid.UUID, starts_on: date, ends_on: date | None = None, **values: Any
    ) -> uuid.UUID:
        holiday = PublicHoliday(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            work_calendar_id=calendar_id,
            starts_on=starts_on,
            ends_on=ends_on or starts_on,
            **({"name_en": "Synthetic holiday"} | values),
        )
        self.session.add(holiday)
        await self.session.commit()
        return holiday.id

    async def event(
        self,
        organizer: Person,
        *invited: Person,
        answers: Collection[AttendeeResponse] = (),
        **values: Any,
    ) -> uuid.UUID:
        """An hour's meeting next week that only its invitees see. `answers` are the first
        invitees', in order; the others haven't answered."""
        self._sequence += 1
        starts_at: datetime = values.pop("starts_at", ahead())
        department = values.get("department_id") is not None
        visibility = EventVisibility.DEPARTMENT if department else EventVisibility.INVITEES
        defaults: dict[str, Any] = {
            "title": f"Synthetic event {self._sequence:03d}",
            "event_type": CalendarEventType.MEETING,
            "visibility": visibility,
            "status": EventStatus.SCHEDULED,
            "ends_at": starts_at + timedelta(hours=1),
        }
        event = CalendarEvent(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            organizer_user_id=organizer.user_id,
            starts_at=starts_at,
            **(defaults | values),
        )
        self.session.add(event)
        await self.session.flush()
        given = list(answers) + [AttendeeResponse.PENDING] * (len(invited) - len(answers))
        for person, response in zip(invited, given, strict=True):
            pending = response is AttendeeResponse.PENDING
            self.session.add(
                EventAttendee(
                    organization_id=self.organization_id,
                    calendar_event_id=event.id,
                    user_id=person.user_id,
                    response=response,
                    responded_at=None if pending else datetime.now(UTC),
                )
            )
        await self.session.commit()
        return event.id

    async def reload(self, event_id: uuid.UUID) -> CalendarEvent:
        statement = (
            select(CalendarEvent)
            .where(CalendarEvent.id == event_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def answers(self, event_id: uuid.UUID) -> dict[uuid.UUID, str]:
        """Everyone invited to the event, with their answer."""
        statement = select(EventAttendee.user_id, EventAttendee.response).where(
            EventAttendee.calendar_event_id == event_id
        )
        return {row.user_id: row.response for row in await self.session.execute(statement)}

    async def told(self, event_id: uuid.UUID) -> dict[str, dict[str, Any]]:
        """The outbox events about it, by the last part of their type, each once at most."""
        statement = select(OutboxEvent.event_type, OutboxEvent.payload).where(
            OutboxEvent.aggregate_id == event_id
        )
        rows = (await self.session.execute(statement)).all()
        told = {row.event_type.rsplit(".", 1)[-1]: row.payload for row in rows}
        assert len(told) == len(rows)
        return told
