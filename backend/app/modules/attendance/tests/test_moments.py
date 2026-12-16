"""Which day a moment belongs to, and until when a day is open (D-104): no database."""

from datetime import UTC, datetime
from typing import Final

import pytest

from app.modules.attendance.enums import PlanSource, WorkMode
from app.modules.attendance.moments import closes_at, day_of, is_over, opens_at
from app.modules.attendance.plan import PlannedDay, Work
from app.modules.attendance.tests.support import SUNDAY, at, day
from app.modules.calendar.interface import DayKind

CAIRO: Final = "Africa/Cairo"


def planned(number: int, hours: tuple[str, str] | None = None, zone: str = CAIRO) -> PlannedDay:
    on = day(number)
    if hours is None:
        return PlannedDay(on, zone, DayKind.DAY_OFF, PlanSource.SCHEDULE, None, None)
    start, end = (at(each, zone) for each in hours)
    work = Work(start, end, 0, WorkMode.OFFICE, None, None)
    return PlannedDay(on, zone, DayKind.WORKING, PlanSource.SCHEDULE, work, None)


DAYS: Final = [
    planned(0, ("0 08:00", "0 16:00")),
    planned(1, ("1 22:00", "2 06:00")),
    planned(2, ("2 22:00", "3 06:00")),
    planned(3),
    planned(4, ("4 00:30", "4 08:30")),
]


@pytest.mark.parametrize(
    ("moment", "number"),
    [
        ("0 08:00", 0),  # On time.
        ("0 03:59", 0),  # Hours early, and that date all the same.
        ("0 12:00", 0),
        ("0 16:00", 0),  # The shift is over. The date isn't.
        ("0 23:59", 0),
        ("1 00:30", 1),
        ("1 22:00", 1),
        ("2 05:59", 1),  # The night began the day before.
        ("2 06:00", 2),  # It is over: back for an hour, on the next date.
        ("3 02:00", 2),
        ("3 06:00", 3),
        ("3 20:29", 3),
        ("3 20:30", 4),  # Four hours before a shift that begins after midnight.
        ("4 00:30", 4),
        ("4 23:00", 4),
        ("5 00:00", None),
        ("-1 23:00", None),
    ],
)
def test_the_day_a_moment_belongs_to(moment: str, number: int | None) -> None:
    found = day_of(DAYS, at(moment))
    assert (found.date if found else None) == (day(number) if number is not None else None)


def test_coming_back_during_a_shift_goes_before_the_next_one() -> None:
    """Also when the next one is nearer."""
    days = [planned(0, ("0 20:00", "1 06:00")), planned(1, ("1 06:30", "1 14:00"))]
    assert day_of(days, at("1 05:30")) == days[0]
    assert day_of(days, at("1 06:10")) == days[1]


def test_of_two_shifts_at_once_the_later_one_counts() -> None:
    days = [planned(0, ("0 08:00", "1 10:00")), planned(1, ("1 08:00", "1 16:00"))]
    assert day_of(days, at("1 09:00")) == days[1]


def test_of_two_shifts_ahead_the_first_one_counts() -> None:
    days = [planned(0, ("0 22:00", "0 23:30")), planned(1, ("1 00:30", "1 08:30"))]
    assert day_of(days, at("0 21:00")) == days[0]


def test_a_date_is_the_one_where_the_day_is_lived() -> None:
    moment = datetime(2027, 3, 7, 22, 30, tzinfo=UTC)
    assert day_of([planned(0), planned(1)], moment) == planned(1)
    riyadh, lisbon = ([planned(0, zone=z), planned(1, zone=z)] for z in ("Asia/Riyadh", "UTC"))
    assert day_of(riyadh, moment) == riyadh[1]
    assert day_of(lisbon, moment) == lisbon[0]


@pytest.mark.parametrize(
    ("planned_end", "last_check_in", "closes"),
    [
        (None, None, "1 00:00"),  # The end of the date.
        ("0 16:00", None, "1 04:00"),  # Twelve hours after the shift.
        ("0 10:00", None, "1 00:00"),  # Never before the date is over.
        ("1 06:00", None, "1 18:00"),
        ("0 16:00", "0 08:00", "1 04:00"),
        ("0 16:00", "0 20:00", "1 12:00"),  # Sixteen hours after the last check-in.
        (None, "0 07:00", "1 00:00"),
        (None, "0 23:00", "1 15:00"),
    ],
)
def test_until_when_a_day_is_open(
    planned_end: str | None, last_check_in: str | None, closes: str
) -> None:
    end = at(planned_end) if planned_end else None
    last = at(last_check_in) if last_check_in else None
    assert closes_at(SUNDAY, CAIRO, end, last) == at(closes)


def test_a_day_is_over_once_nobody_can_come_for_it() -> None:
    sunday = DAYS[0]
    assert not is_over(sunday, at("1 03:59"))
    assert is_over(sunday, at("1 04:00"))
    assert not is_over(DAYS[3], at("3 23:59"))
    assert is_over(DAYS[3], at("4 00:00"))


def test_from_when_a_day_is_open() -> None:
    assert opens_at(DAYS[0]) == at("0 00:00")
    assert opens_at(DAYS[3]) == at("3 00:00")
    assert opens_at(DAYS[4]) == at("3 20:30")
