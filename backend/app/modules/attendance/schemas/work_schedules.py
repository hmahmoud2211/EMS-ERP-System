"""Schemas for work schedules: the shifts of a week, or of a longer cycle (D-103)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models.schedules import CYCLE_DAYS_RANGE, DAYS_IN_WEEK
from app.modules.attendance.schemas.shifts import ShiftSummary
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Day, Name, Timezone

CycleDays = Annotated[
    int,
    Field(
        ge=CYCLE_DAYS_RANGE[0],
        le=CYCLE_DAYS_RANGE[1],
        description="How many days until it starts again. 7 for a weekly one",
    ),
]
_STARTS = "Any day 1 of the cycle. Null: it repeats weekly, and its days are weekdays"
_TIMEZONE = "Null: the time zone of the employee's work calendar"
_HOLIDAYS = "Whether the holidays of the employee's work calendar are days off"


class ScheduledDay(RequestSchema):
    day: int = Field(
        ge=CYCLE_DAYS_RANGE[0],
        le=CYCLE_DAYS_RANGE[1],
        description="From 1. Of a weekly schedule, the ISO 8601 weekday: Monday is 1, Sunday is 7",
    )
    shift_id: uuid.UUID
    work_mode: WorkMode = WorkMode.OFFICE


type ScheduledDays = Annotated[
    list[ScheduledDay], Field(min_length=1, max_length=CYCLE_DAYS_RANGE[1])
]


class WorkScheduleCreate(RequestSchema):
    """At least one name is required. A day left out of `days` is off."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    cycle_days: CycleDays = DAYS_IN_WEEK
    cycle_starts_on: Day | None = Field(default=None, description=_STARTS)
    timezone: Timezone | None = Field(default=None, description=_TIMEZONE)
    follows_holidays: bool = Field(default=True, description=_HOLIDAYS)
    days: ScheduledDays


class WorkScheduleUpdate(UpdateSchema):
    """`days` replaces the schedule's list."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"code", "cycle_days", "follows_holidays", "days"}
    )

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    cycle_days: CycleDays | None = None
    cycle_starts_on: Day | None = Field(default=None, description=_STARTS)
    timezone: Timezone | None = Field(default=None, description=_TIMEZONE)
    follows_holidays: bool | None = Field(default=None, description=_HOLIDAYS)
    days: ScheduledDays | None = None


class WorkScheduleSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class WorkScheduleListItem(WorkScheduleSummary):
    cycle_days: int
    cycle_starts_on: date | None
    timezone: str | None
    follows_holidays: bool
    status: RecordStatus
    version: int


class ScheduledDayRead(ResponseSchema):
    day: int
    shift: ShiftSummary
    work_mode: WorkMode


class WorkScheduleRead(WorkScheduleListItem):
    # In order. The others are off.
    days: list[ScheduledDayRead]
    created_at: datetime
    updated_at: datetime
