"""Schemas for how an organization counts attendance (D-104)."""

from datetime import date
from typing import Annotated

from pydantic import Field

from app.modules.attendance.models.settings import (
    CORRECTION_DAYS_RANGE,
    GRACE_MINUTES_RANGE,
    OFFLINE_HOURS_RANGE,
)
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day

GraceMinutes = Annotated[int, Field(ge=GRACE_MINUTES_RANGE[0], le=GRACE_MINUTES_RANGE[1])]


class AttendanceSettingsUpdate(RequestSchema):
    """All of them, each time."""

    late_grace_minutes: GraceMinutes = Field(
        description="Up to this late counts as on time. Beyond it, every minute counts"
    )
    early_leave_grace_minutes: GraceMinutes = Field(
        description="Up to this early to leave counts as on time. Beyond it, every minute counts"
    )
    absences_from: Day | None = Field(
        description="The first day whose absences are recorded. Null: none are"
    )
    correction_days: int = Field(
        ge=CORRECTION_DAYS_RANGE[0],
        le=CORRECTION_DAYS_RANGE[1],
        description="How many days back somebody may ask for a correction, or for overtime",
    )
    offline_hours: int = Field(
        ge=OFFLINE_HOURS_RANGE[0],
        le=OFFLINE_HOURS_RANGE[1],
        description="How long a check-in or check-out may wait on a phone without a connection",
    )
    location_required: bool = Field(
        description="Nobody checks in outside the business locations, except to work remotely on a"
        " day planned so. Only with the flag `attendance.location_check` on"
    )


class AttendanceSettingsRead(ResponseSchema):
    late_grace_minutes: int
    early_leave_grace_minutes: int
    absences_from: date | None
    correction_days: int
    offline_hours: int
    location_required: bool
