"""Which days of a leave count (D-107)."""

from datetime import date
from decimal import Decimal
from typing import Final

import pytest

from app.modules.attendance.interface import DayPart, PlannedDay
from app.modules.calendar.interface import DayKind
from app.modules.leave.counting import LeaveSpan, counted_days, taken_by_day
from app.modules.leave.enums import DayCount

D = Decimal
SUNDAY: Final = date(2027, 3, 7)
WORKING, OFF = DayKind.WORKING, DayKind.DAY_OFF
HOLIDAY, HALF = DayKind.HOLIDAY, DayKind.HALF_HOLIDAY


def on(number: int) -> date:
    return date.fromordinal(SUNDAY.toordinal() + number)


def planned(*kinds: DayKind | None) -> list[PlannedDay]:
    return [
        PlannedDay(on(i), "Africa/Cairo", kind, None, None, None) for i, kind in enumerate(kinds)
    ]


def count(
    span: LeaveSpan, *kinds: DayKind | None, by: DayCount = DayCount.WORKING_DAYS
) -> list[tuple[int, DayPart, Decimal]]:
    counted = counted_days(span, planned(*kinds), by)
    assert counted is not None
    return [((day.leave_date - SUNDAY).days, day.part, day.days) for day in counted]


def test_days_off_and_holidays_inside_a_leave_are_not_taken() -> None:
    span = LeaveSpan(on(0), on(4))
    counted = count(span, WORKING, HOLIDAY, HALF, OFF, WORKING)
    full = DayPart.FULL
    assert counted == [(0, full, D(1)), (2, full, D("0.5")), (4, full, D(1))]


def test_calendar_days_all_count() -> None:
    span = LeaveSpan(on(0), on(3), starts_midday=True)
    counted = count(span, WORKING, HOLIDAY, OFF, WORKING, by=DayCount.CALENDAR_DAYS)
    assert [days for _, _, days in counted] == [D("0.5"), D(1), D(1), D(1)]


def test_only_days_to_work_have_something_to_be_excused_from() -> None:
    counted = counted_days(
        LeaveSpan(on(0), on(3)), planned(WORKING, OFF, HOLIDAY, None), DayCount.CALENDAR_DAYS
    )
    assert counted is not None
    assert [day.is_worked for day in counted] == [True, False, False, True]


def test_either_end_may_be_half_a_day() -> None:
    span = LeaveSpan(on(0), on(2), starts_midday=True, ends_midday=True)
    assert count(span, WORKING, WORKING, WORKING) == [
        (0, DayPart.AFTERNOON, D("0.5")),
        (1, DayPart.FULL, D(1)),
        (2, DayPart.MORNING, D("0.5")),
    ]


def test_half_of_a_half_holiday_is_still_half_a_day() -> None:
    span = LeaveSpan(on(0), on(0), ends_midday=True)
    assert count(span, HALF) == [(0, DayPart.MORNING, D("0.5"))]


def test_nothing_is_counted_while_nothing_says_which_days_are_worked() -> None:
    span = LeaveSpan(on(0), on(1))
    assert counted_days(span, planned(WORKING, None), DayCount.WORKING_DAYS) is None
    assert counted_days(span, planned(WORKING, None), DayCount.CALENDAR_DAYS) is not None


def test_a_leave_is_taken_on_its_first_day_in_each_leave_year() -> None:
    days = [(date(2027, 12, 30), D(1)), (date(2028, 1, 2), D(1)), (date(2028, 1, 3), D("0.5"))]
    assert taken_by_day(date(2027, 12, 29), days, 1) == {
        date(2027, 12, 29): D(-1),
        date(2028, 1, 1): D("-1.5"),
    }
    assert taken_by_day(date(2027, 12, 29), days, 7) == {date(2027, 12, 29): D("-2.5")}


@pytest.mark.parametrize(
    ("first", "second", "overlap"),
    [
        (LeaveSpan(on(0), on(2)), LeaveSpan(on(2), on(4)), True),
        (LeaveSpan(on(0), on(2)), LeaveSpan(on(3), on(4)), False),
        (LeaveSpan(on(0), on(2), ends_midday=True), LeaveSpan(on(2), on(4)), True),
        (
            LeaveSpan(on(0), on(2), ends_midday=True),
            LeaveSpan(on(2), on(4), starts_midday=True),
            False,
        ),
        (LeaveSpan(on(0), on(6)), LeaveSpan(on(2), on(2), starts_midday=True), True),
    ],
)
def test_one_leave_may_end_at_midday_and_the_next_begin(
    first: LeaveSpan, second: LeaveSpan, overlap: bool
) -> None:
    assert first.overlaps(second) is overlap
    assert second.overlaps(first) is overlap
