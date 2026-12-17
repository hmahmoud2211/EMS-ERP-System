"""Schemas for the leave year (D-107)."""

from datetime import date
from typing import Annotated

from pydantic import Field

from app.shared.schemas.base import RequestSchema, ResponseSchema


class LeaveYearRead(ResponseSchema):
    starts_on: date
    ends_on: date


class LeaveSettingsUpdate(RequestSchema):
    year_start_month: Annotated[
        int, Field(ge=1, le=12, description="The month whose first day begins a leave year")
    ]


class LeaveSettingsRead(ResponseSchema):
    year_start_month: int
    # Once days were given by it, the month stays.
    is_locked: bool
    current_year: LeaveYearRead
