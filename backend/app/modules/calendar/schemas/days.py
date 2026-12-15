"""Schemas for the days of a work calendar (D-093)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.modules.calendar.enums import DayKind
from app.modules.calendar.schemas.work_calendars import WorkCalendarSummary
from app.shared.schemas.base import ResponseSchema


@dataclass(frozen=True, slots=True)
class Period:
    """From one day to another, both included."""

    start: date
    end: date


class HolidaySummary(ResponseSchema):
    name_en: str | None
    name_ar: str | None


class CalendarDay(ResponseSchema):
    date: date
    kind: DayKind
    # `HH:MM` in the calendar's time zone, also on a holiday; null on a day off.
    start_time: str | None
    end_time: str | None
    holiday: HolidaySummary | None


class CalendarDays(ResponseSchema):
    """`calendar` is null, and `days` empty, while the organization has no work calendar."""

    calendar: WorkCalendarSummary | None
    timezone: str
    # A decimal string: half a holiday counts as half a day.
    working_days: Decimal | None
    days: list[CalendarDay]
