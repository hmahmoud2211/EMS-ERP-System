"""Leave years, and months of service (D-107): plain arithmetic over dates."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final

MONTHS: Final = 12
ONE_DAY: Final = timedelta(days=1)


def add_months(on: date, months: int) -> date:
    """The same day of another month, or its last one where it is shorter."""
    index = on.year * MONTHS + on.month - 1 + months
    year, month = index // MONTHS, index % MONTHS + 1
    return date(year, month, min(on.day, monthrange(year, month)[1]))


def months_served(joined_on: date, on: date) -> int:
    """Whole months from the day somebody joined to the day itself."""
    months = (on.year - joined_on.year) * MONTHS + on.month - joined_on.month
    if on < add_months(joined_on, months):
        months -= 1
    return max(0, months)


@dataclass(frozen=True, slots=True, order=True)
class LeaveYear:
    """Twelve months from the first day of one."""

    start: date

    @property
    def end(self) -> date:
        return self.next.start - ONE_DAY

    @property
    def next(self) -> LeaveYear:
        return LeaveYear(add_months(self.start, MONTHS))

    @property
    def previous(self) -> LeaveYear:
        return LeaveYear(add_months(self.start, -MONTHS))

    def months(self) -> list[tuple[date, date]]:
        """The first and the last day of each."""
        firsts = [add_months(self.start, number) for number in range(MONTHS + 1)]
        return [(first, firsts[i + 1] - ONE_DAY) for i, first in enumerate(firsts[:-1])]


def year_of(on: date, start_month: int) -> LeaveYear:
    """The leave year that a day is in."""
    year = on.year if on.month >= start_month else on.year - 1
    return LeaveYear(date(year, start_month, 1))


def years_between(first: LeaveYear, last: LeaveYear) -> list[LeaveYear]:
    """Both included."""
    years = []
    while first <= last:
        years.append(first)
        first = first.next
    return years
