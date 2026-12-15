"""Schemas for work calendars and their holidays (D-093)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.calendar.models.work_calendars import WEEKDAY_RANGE
from app.modules.organizations.interface import BranchSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name, Timezone

MAX_BRANCHES: Final = 200

type Weekday = Annotated[
    int,
    Field(
        ge=WEEKDAY_RANGE[0], le=WEEKDAY_RANGE[1], description="ISO 8601: Monday is 1, Sunday is 7"
    ),
]
# `HH:MM`, in the calendar's time zone (API_CONVENTIONS §3).
type ClockTime = Annotated[
    str,
    StringConstraints(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$"),
    Field(examples=["08:30"]),
]


class WorkingHours(RequestSchema):
    """A day that is worked. It ends on the same day: shifts over midnight are attendance's."""

    weekday: Weekday
    start_time: ClockTime
    end_time: ClockTime


type WorkingWeek = Annotated[list[WorkingHours], Field(min_length=1, max_length=7)]
type BranchIds = Annotated[list[uuid.UUID], Field(max_length=MAX_BRANCHES)]


class WorkCalendarCreate(RequestSchema):
    """At least one name is required. A weekday left out of `days` is a day off. The first
    calendar of an organization becomes its default."""

    name_en: Name | None = None
    name_ar: Name | None = None
    timezone: Timezone | None = Field(
        default=None, description="Null: the organization's time zone"
    )
    days: WorkingWeek
    branch_ids: BranchIds = Field(
        default_factory=list, description="The branches that use it instead of the default one"
    )


class WorkCalendarUpdate(UpdateSchema):
    """`days` and `branch_ids` replace the calendar's lists."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"days", "branch_ids"})

    name_en: Name | None = None
    name_ar: Name | None = None
    timezone: Timezone | None = None
    days: WorkingWeek | None = None
    branch_ids: BranchIds | None = None


class WorkCalendarSummary(ResponseSchema):
    id: uuid.UUID
    name_en: str | None
    name_ar: str | None


class WorkCalendarRead(WorkCalendarSummary):
    timezone: str | None
    is_default: bool
    days: list[WorkingHours]
    branches: list[BranchSummary]
    version: int
    created_at: datetime
    updated_at: datetime


class HolidayCreate(RequestSchema):
    """At least one name is required. Without `ends_on` it is one day."""

    name_en: Name | None = None
    name_ar: Name | None = None
    starts_on: date
    ends_on: date | None = None
    is_half_day: bool = False


class HolidayUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"starts_on", "ends_on", "is_half_day"})

    name_en: Name | None = None
    name_ar: Name | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    is_half_day: bool | None = None


class HolidayRead(ResponseSchema):
    id: uuid.UUID
    name_en: str | None
    name_ar: str | None
    starts_on: date
    ends_on: date
    is_half_day: bool
    version: int
    created_at: datetime
    updated_at: datetime
