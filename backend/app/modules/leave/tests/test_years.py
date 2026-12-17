"""Leave years and months of service (D-107)."""

from datetime import date

import pytest

from app.modules.leave.years import LeaveYear, add_months, months_served, year_of, years_between


@pytest.mark.parametrize(
    ("on", "months", "expected"),
    [
        (date(2027, 1, 31), 1, date(2027, 2, 28)),
        (date(2028, 1, 31), 1, date(2028, 2, 29)),
        (date(2027, 11, 15), 3, date(2028, 2, 15)),
        (date(2027, 3, 31), -1, date(2027, 2, 28)),
        (date(2027, 1, 10), -1, date(2026, 12, 10)),
        (date(2027, 6, 1), 0, date(2027, 6, 1)),
    ],
)
def test_a_month_later_is_the_same_day_or_the_last_one(
    on: date, months: int, expected: date
) -> None:
    assert add_months(on, months) == expected


@pytest.mark.parametrize(
    ("joined_on", "on", "months"),
    [
        (date(2026, 1, 15), date(2026, 1, 15), 0),
        (date(2026, 1, 15), date(2026, 2, 14), 0),
        (date(2026, 1, 15), date(2026, 2, 15), 1),
        (date(2026, 1, 31), date(2026, 2, 28), 1),
        (date(2026, 1, 15), date(2036, 1, 15), 120),
        (date(2026, 1, 15), date(2025, 12, 1), 0),
    ],
)
def test_months_of_service_are_whole(joined_on: date, on: date, months: int) -> None:
    assert months_served(joined_on, on) == months


def test_a_leave_year_begins_with_its_month() -> None:
    assert year_of(date(2027, 6, 30), 7) == LeaveYear(date(2026, 7, 1))
    assert year_of(date(2027, 7, 1), 7) == LeaveYear(date(2027, 7, 1))
    year = year_of(date(2027, 12, 31), 1)
    assert (year.start, year.end) == (date(2027, 1, 1), date(2027, 12, 31))
    assert (year.previous.end, year.next.start) == (date(2026, 12, 31), date(2028, 1, 1))


def test_a_leave_year_has_twelve_whole_months() -> None:
    months = LeaveYear(date(2027, 7, 1)).months()
    assert len(months) == 12
    assert months[0] == (date(2027, 7, 1), date(2027, 7, 31))
    assert months[7] == (date(2028, 2, 1), date(2028, 2, 29))
    assert months[-1] == (date(2028, 6, 1), date(2028, 6, 30))


def test_years_between_are_both_and_those_in_between() -> None:
    first, last = LeaveYear(date(2026, 1, 1)), LeaveYear(date(2028, 1, 1))
    assert [year.start.year for year in years_between(first, last)] == [2026, 2027, 2028]
    assert years_between(last, first) == []
