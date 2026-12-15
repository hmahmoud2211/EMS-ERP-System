"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. The planner, who calls every endpoint, organizes one event and
is invited to another. The work calendar isn't the default, so it can be made that, and deleted.
"""

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.calendar import permissions
from app.modules.calendar.tests.support import CALENDARS, DAYS, EVENTS, Agenda, ahead, hours
from tests.support.api import Endpoint

HOLIDAY = date(2027, 3, 10)


@dataclass(frozen=True)
class CalendarRecords:
    planner: Person
    work_calendar_id: uuid.UUID
    holiday_id: uuid.UUID
    event_id: uuid.UUID
    invitation_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> CalendarRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(4)]
    return CalendarRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def calendar_records(agenda: Agenda) -> CalendarRecords:
    planner, colleague = await agenda.people(2)
    await agenda.work_calendar(is_default=True)
    calendar_id = await agenda.work_calendar()
    return CalendarRecords(
        planner,
        calendar_id,
        await agenda.holiday(calendar_id, HOLIDAY),
        await agenda.event(planner, colleague),
        await agenda.event(colleague, planner),
    )


type CalendarEndpoint = Endpoint[CalendarRecords]


def _event(_: CalendarRecords) -> dict[str, Any]:
    starts_at = ahead()
    return {
        "title": "Synthetic meeting",
        "event_type": "meeting",
        "visibility": "invitees",
        "starts_at": starts_at.isoformat(),
        "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
    }


def _holiday(_: CalendarRecords) -> dict[str, Any]:
    return {"name_en": "Synthetic holiday", "starts_on": "2027-05-20"}


def _unchanged(_: CalendarRecords) -> dict[str, Any]:
    return {"version": 1}


def _renamed(_: CalendarRecords) -> dict[str, Any]:
    return {"version": 1, "name_ar": "تجريبي"}


CALENDAR = f"{CALENDARS}/{{id}}"
HOLIDAYS = f"{CALENDARS}/{{parent}}/holidays"
EVENT = f"{EVENTS}/{{id}}"
VIEW, CREATE = permissions.VIEW, permissions.EVENTS_CREATE
CLOCK, OFF = permissions.WORK_CALENDARS_MANAGE, permissions.HOLIDAYS_MANAGE

ENDPOINTS: Final[list[CalendarEndpoint]] = [
    Endpoint("GET", CALENDARS, VIEW, "work_calendar"),
    Endpoint(
        "POST",
        CALENDARS,
        CLOCK,
        "work_calendar",
        lambda _: {"name_en": "Synthetic calendar", "days": hours()},
    ),
    Endpoint("GET", CALENDAR, VIEW, "work_calendar"),
    Endpoint("PATCH", CALENDAR, CLOCK, "work_calendar", _renamed),
    Endpoint("POST", f"{CALENDAR}/actions/make-default", CLOCK, "work_calendar", _unchanged),
    Endpoint("DELETE", CALENDAR, CLOCK, "work_calendar"),
    Endpoint("GET", HOLIDAYS, VIEW, "holiday", parent="work_calendar"),
    Endpoint("POST", HOLIDAYS, OFF, "holiday", _holiday, parent="work_calendar"),
    Endpoint("PATCH", f"{HOLIDAYS}/{{id}}", OFF, "holiday", _renamed, parent="work_calendar"),
    Endpoint("DELETE", f"{HOLIDAYS}/{{id}}", OFF, "holiday", parent="work_calendar"),
    Endpoint("GET", DAYS, VIEW, "work_calendar", query="start_date=2027-03-01&end_date=2027-03-31"),
    Endpoint("GET", EVENTS, VIEW, "event"),
    Endpoint("POST", EVENTS, CREATE, "event", _event),
    Endpoint("GET", EVENT, VIEW, "event"),
    Endpoint("PATCH", EVENT, VIEW, "event", lambda _: {"version": 1, "title": "Renamed"}),
    Endpoint("POST", f"{EVENT}/actions/cancel", VIEW, "event", _unchanged),
    Endpoint(
        "POST",
        f"{EVENT}/actions/respond",
        VIEW,
        "invitation",
        lambda _: {"response": "accepted"},
    ),
]
