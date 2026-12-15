"""Schemas for calendar events and their invitations (D-093)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final, Literal

from pydantic import AwareDatetime, Field, StringConstraints

from app.modules.calendar.enums import (
    AttendeeResponse,
    CalendarEventType,
    EventStatus,
    EventVisibility,
)
from app.modules.calendar.models.events import (
    DESCRIPTION_MAX_LENGTH,
    LOCATION_MAX_LENGTH,
    REMIND_MINUTES_RANGE,
    TITLE_MAX_LENGTH,
)
from app.modules.organizations.interface import DepartmentSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema

MAX_ATTENDEES: Final = 200

type Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH)
]
type Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
type Location = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LOCATION_MAX_LENGTH)
]
type RemindMinutes = Annotated[
    int, Field(ge=REMIND_MINUTES_RANGE[0], le=REMIND_MINUTES_RANGE[1], examples=[15])
]
type Attendees = Annotated[list[uuid.UUID], Field(max_length=MAX_ATTENDEES)]


class EventCreate(RequestSchema):
    """An all-day event has `starts_on` and `ends_on`, its first and last day; any other has
    `starts_at` and `ends_at`. The caller is its organizer, and is never an attendee: their own id
    in `attendee_user_ids` is left out."""

    title: Title
    description: Description | None = None
    location: Location | None = None
    event_type: CalendarEventType
    visibility: EventVisibility
    department_id: uuid.UUID | None = Field(
        default=None, description="Required for, and only for, a department's event"
    )
    all_day: bool = False
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    remind_minutes_before: RemindMinutes | None = None
    attendee_user_ids: Attendees = Field(default_factory=list)


class EventUpdate(UpdateSchema):
    """`attendee_user_ids` replaces the list; those who stay keep their answers, unless the time
    changes, which asks everyone again."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"title", "event_type", "visibility", "all_day", "attendee_user_ids"}
    )

    title: Title | None = None
    description: Description | None = None
    location: Location | None = None
    event_type: CalendarEventType | None = None
    visibility: EventVisibility | None = None
    department_id: uuid.UUID | None = None
    all_day: bool | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    remind_minutes_before: RemindMinutes | None = None
    attendee_user_ids: Attendees | None = None


class EventAnswer(RequestSchema):
    response: Literal[AttendeeResponse.ACCEPTED, AttendeeResponse.DECLINED]


class AttendeeRead(ResponseSchema):
    user: UserSummary | None
    response: AttendeeResponse
    responded_at: datetime | None


class EventListItem(ResponseSchema):
    id: uuid.UUID
    title: str
    location: str | None
    event_type: CalendarEventType
    visibility: EventVisibility
    department: DepartmentSummary | None
    organizer: UserSummary | None
    status: EventStatus
    all_day: bool
    starts_at: datetime
    ends_at: datetime
    # The first and last day of an all-day event; null for a timed one.
    starts_on: date | None
    ends_on: date | None
    # Null unless the caller is invited.
    my_response: AttendeeResponse | None
    version: int
    created_at: datetime
    updated_at: datetime


class EventRead(EventListItem):
    description: str | None
    remind_minutes_before: int | None
    attendees: list[AttendeeRead]
    can_update: bool
