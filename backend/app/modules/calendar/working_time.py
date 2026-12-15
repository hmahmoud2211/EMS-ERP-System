"""Which days a work calendar works, and how many there are in a period (D-093).

Plain arithmetic over what `WorkCalendarRepository.schedule` loaded, with no database of its own.
"""

import uuid
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Final

from app.modules.calendar.enums import DayKind

FULL_DAY: Final = Decimal(1)
HALF_DAY: Final = Decimal("0.5")
_WORKED: Final = {DayKind.WORKING: FULL_DAY, DayKind.HALF_HOLIDAY: HALF_DAY}


@dataclass(frozen=True, slots=True)
class Hours:
    start_time: time
    end_time: time


@dataclass(frozen=True, slots=True)
class Holiday:
    starts_on: date
    ends_on: date
    is_half_day: bool
    name_en: str | None
    name_ar: str | None


@dataclass(frozen=True, slots=True)
class WorkDay:
    date: date
    kind: DayKind
    # The calendar's hours for the weekday, also of a holiday; None on a day off.
    hours: Hours | None
    holiday: Holiday | None

    @property
    def worked(self) -> Decimal:
        """1 for a working day, 0.5 for half a holiday, otherwise 0."""
        return _WORKED.get(self.kind, Decimal(0))


@dataclass(frozen=True)
class WorkSchedule:
    """A work calendar from `start` to `end`, both included."""

    work_calendar_id: uuid.UUID
    # Where the hours are worked: an IANA time zone.
    timezone: str
    start: date
    end: date
    # By ISO weekday, Monday 1 to Sunday 7. A missing one is a day off.
    week: Mapping[int, Hours]
    # Every holiday of the calendar that falls in the period.
    holidays: tuple[Holiday, ...]

    def day(self, on: date) -> WorkDay:
        if not self.start <= on <= self.end:
            msg = f"{on} is outside the schedule's period"
            raise ValueError(msg)
        holidays = [each for each in self.holidays if each.starts_on <= on <= each.ends_on]
        # A whole holiday beats half a one on the same date.
        holiday = min(holidays, key=lambda each: (each.is_half_day, each.starts_on), default=None)
        hours = self.week.get(on.isoweekday())
        return WorkDay(on, _kind(hours, holiday), hours, holiday)

    def days(self) -> Iterator[WorkDay]:
        for offset in range((self.end - self.start).days + 1):
            yield self.day(self.start + timedelta(days=offset))

    def working_days(self) -> Decimal:
        """How many working days the period has, counting half a holiday as half a day."""
        return sum((day.worked for day in self.days()), Decimal(0))


def _kind(hours: Hours | None, holiday: Holiday | None) -> DayKind:
    if hours is None:
        return DayKind.DAY_OFF
    if holiday is None:
        return DayKind.WORKING
    return DayKind.HALF_HOLIDAY if holiday.is_half_day else DayKind.HOLIDAY
