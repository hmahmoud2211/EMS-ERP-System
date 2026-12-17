"""Schemas for how the weeks run (D-109)."""

from datetime import date
from typing import Annotated

from pydantic import Field

from app.modules.timesheets.models.settings import WEEKDAY_RANGE
from app.shared.schemas.base import RequestSchema, ResponseSchema


class WeekRead(ResponseSchema):
    starts_on: date
    ends_on: date


class TimesheetSettingsUpdate(RequestSchema):
    week_start: Annotated[
        int,
        Field(
            ge=WEEKDAY_RANGE[0],
            le=WEEKDAY_RANGE[1],
            description="The weekday that begins a week, as in ISO 8601: Monday is 1, Sunday is 7",
        ),
    ]


class TimesheetSettingsRead(ResponseSchema):
    week_start: int
    # Once there is a sheet, it stays.
    is_locked: bool
    current_week: WeekRead
