"""Schemas for shifts: hours to work on one day (D-103)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.attendance.models.schedules import BREAK_MINUTES_RANGE
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import ClockTime, ClockTimeRead, Code, Name

_END = "Of the next day, unless it is later than the start: 08:00 to 08:00 is 24 hours"
BreakMinutes = Annotated[
    int,
    Field(
        ge=BREAK_MINUTES_RANGE[0],
        le=BREAK_MINUTES_RANGE[1],
        description="Rest within the shift, not counted as worked. Shorter than the shift",
    ),
]


class ShiftCreate(RequestSchema):
    """At least one name is required. The hours are in the time zone of the schedule, or of the
    employee's work calendar."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    start_time: ClockTime
    end_time: ClockTime = Field(description=_END)
    break_minutes: BreakMinutes = 0


class ShiftUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"code", "start_time", "end_time", "break_minutes"}
    )

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    start_time: ClockTime | None = None
    end_time: ClockTime | None = Field(default=None, description=_END)
    break_minutes: BreakMinutes | None = None


class ShiftSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    start_time: ClockTimeRead
    end_time: ClockTimeRead
    break_minutes: int


class ShiftRead(ShiftSummary):
    # From the start to the end, the break included.
    duration_minutes: int
    ends_next_day: bool
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
