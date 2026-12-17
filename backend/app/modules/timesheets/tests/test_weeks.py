"""Which week a day is in (D-109)."""

from datetime import date, timedelta

import pytest

from app.modules.timesheets.services.timesheets import days_late
from app.modules.timesheets.weeks import Week, week_of

# 2027-03-07 is a Sunday.
SUNDAY = date(2027, 3, 7)


@pytest.mark.parametrize("starts_on", range(1, 8))
def test_a_week_begins_on_the_organizations_day(starts_on: int) -> None:
    """Whichever of its days one asks for."""
    for number in range(14):
        day = SUNDAY + timedelta(days=number)
        week = week_of(day, starts_on)
        assert week.start.isoweekday() == starts_on
        assert week.start <= day <= week.end
        assert (week.end - week.start).days == 6


def test_the_first_and_the_last_day_are_of_the_same_week() -> None:
    assert week_of(SUNDAY, 7) == Week(SUNDAY)
    assert week_of(SUNDAY + timedelta(days=6), 7) == Week(SUNDAY)
    assert week_of(SUNDAY + timedelta(days=7), 7) == Week(SUNDAY + timedelta(days=7))
    assert week_of(SUNDAY, 1) == Week(SUNDAY - timedelta(days=6))


@pytest.mark.parametrize(("days", "late"), [(0, 0), (6, 0), (7, 1), (20, 14)])
def test_a_sheet_is_late_once_its_week_is_over(days: int, late: int) -> None:
    assert days_late(SUNDAY, SUNDAY + timedelta(days=days)) == late
