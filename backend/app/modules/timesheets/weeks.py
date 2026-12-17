"""The weeks that timesheets are for (D-109). The organization says which day begins one."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final

DAYS_IN_WEEK: Final = 7


@dataclass(frozen=True, slots=True)
class Week:
    start: date

    @property
    def end(self) -> date:
        return self.start + timedelta(days=DAYS_IN_WEEK - 1)


def week_of(day: date, starts_on: int) -> Week:
    """The week a day is in. `starts_on` is an ISO weekday: Monday 1 to Sunday 7."""
    return Week(day - timedelta(days=(day.isoweekday() - starts_on) % DAYS_IN_WEEK))
