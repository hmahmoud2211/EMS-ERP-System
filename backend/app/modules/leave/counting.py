"""Which days of a leave count (D-107), with no database of its own."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Final

from app.modules.attendance.interface import DayPart, PlannedDay
from app.modules.calendar.interface import DayKind
from app.modules.leave.enums import DayCount
from app.modules.leave.years import year_of

WHOLE: Final = Decimal(1)
HALF: Final = Decimal("0.5")
_WORKED: Final = {DayKind.WORKING: WHOLE, DayKind.HALF_HOLIDAY: HALF}


@dataclass(frozen=True, slots=True)
class LeaveSpan:
    """The days a leave is asked for. Either end may be a half day: it begins at midday, or ends
    there."""

    starts_on: date
    ends_on: date
    starts_midday: bool = False
    ends_midday: bool = False

    def part_of(self, on: date) -> DayPart:
        if on == self.starts_on and self.starts_midday:
            return DayPart.AFTERNOON
        if on == self.ends_on and self.ends_midday:
            return DayPart.MORNING
        return DayPart.FULL

    def overlaps(self, other: LeaveSpan) -> bool:
        """One may end at midday and the other begin there."""
        (first, last), (others_first, others_last) = self._halves(), other._halves()
        return first < others_last and others_first < last

    def _halves(self) -> tuple[int, int]:
        """The half days from the first to the one after the last."""
        return (
            self.starts_on.toordinal() * 2 + self.starts_midday,
            self.ends_on.toordinal() * 2 + 2 - self.ends_midday,
        )


@dataclass(frozen=True, slots=True)
class CountedDay:
    leave_date: date
    part: DayPart
    days: Decimal
    # Attendance has something to excuse them from.
    is_worked: bool = True


def counted_days(
    span: LeaveSpan, planned: Sequence[PlannedDay], day_count: DayCount
) -> list[CountedDay] | None:
    """Only those that count. A holiday inside a leave isn't taken off the balance, and half of one
    counts as half a day. `None` while nothing says which days are worked."""
    counted = []
    for day in planned:
        part = span.part_of(day.date)
        if day_count is DayCount.CALENDAR_DAYS:
            worth = WHOLE
        elif day.kind is None:
            return None
        else:
            worth = _WORKED.get(day.kind, Decimal(0))
        if worth:
            days = worth if part is DayPart.FULL else min(worth, HALF)
            is_worked = day.kind is None or day.kind in _WORKED
            counted.append(CountedDay(day.date, part, days, is_worked))
    return counted


def taken_by_day(
    starts_on: date, days: Iterable[tuple[date, Decimal]], start_month: int
) -> dict[date, Decimal]:
    """What a leave takes off a balance, with a minus: in each leave year that it touches, all of
    it on its first day there."""
    taken: dict[date, Decimal] = defaultdict(Decimal)
    for on, worth in days:
        taken[max(starts_on, year_of(on, start_month).start)] -= worth
    return dict(taken)
