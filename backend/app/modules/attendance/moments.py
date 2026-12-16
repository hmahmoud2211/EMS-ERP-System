"""Which day a moment belongs to, and until when a day is open (D-104): plain arithmetic, with no
database of its own."""

from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from app.modules.attendance.plan import PlannedDay

# How long before a shift begins somebody may already come for it.
BEFORE_THE_START: Final = timedelta(hours=4)
# How long after the planned end they may still check out, and how long after a check-in: for a
# day without hours, or one that began long after them.
AFTER_THE_END: Final = timedelta(hours=12)
AFTER_A_CHECK_IN: Final = timedelta(hours=16)


def day_of(days: Iterable[PlannedDay], at: datetime) -> PlannedDay | None:
    """The day whose shift is under way, or else begins within four hours, or else whose date it is
    there. So whoever comes back during a night shift is still on the day it began. None when they
    aren't employed that day."""
    days = list(days)
    shifts = [(day.work, day) for day in days if day.work is not None]
    under_way = [
        (work.starts_at, day) for work, day in shifts if work.starts_at <= at < work.ends_at
    ]
    if under_way:
        return max(under_way, key=_first)[1]
    ahead = [
        (work.starts_at, day)
        for work, day in shifts
        if work.starts_at - BEFORE_THE_START <= at < work.starts_at
    ]
    if ahead:
        return min(ahead, key=_first)[1]
    return next((day for day in days if _date_in(day.timezone, at) == day.date), None)


def opens_at(day: PlannedDay) -> datetime:
    """From when somebody may come for the day: four hours before its shift, or the start of its
    date, whichever is first."""
    midnight = start_of(day.date, day.timezone)
    return min(midnight, day.work.starts_at - BEFORE_THE_START) if day.work else midnight


def closes_at(
    on: date, timezone: str, planned_end: datetime | None, last_check_in: datetime | None = None
) -> datetime:
    """Until when somebody may still check out, whichever is latest. Never before the date is over
    there, so a day that was closed isn't come back to."""
    limits = [start_of(on + timedelta(days=1), timezone)]
    if planned_end is not None:
        limits.append(planned_end + AFTER_THE_END)
    if last_check_in is not None:
        limits.append(last_check_in + AFTER_A_CHECK_IN)
    return max(limits)


def is_over(day: PlannedDay, now: datetime) -> bool:
    """Nobody can come for the day any more."""
    return closes_at(day.date, day.timezone, day.work.ends_at if day.work else None) <= now


def start_of(on: date, timezone: str) -> datetime:
    """Midnight there, in UTC."""
    return datetime.combine(on, time(), tzinfo=ZoneInfo(timezone)).astimezone(UTC)


def _first(each: tuple[datetime, PlannedDay]) -> datetime:
    return each[0]


def _date_in(timezone: str, at: datetime) -> date:
    return at.astimezone(ZoneInfo(timezone)).date()
