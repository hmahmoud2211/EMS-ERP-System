"""Which days a work calendar works, and how many (D-093)."""

import uuid
from datetime import date, time, timedelta
from decimal import Decimal

import pytest

from app.modules.calendar.enums import DayKind
from app.modules.calendar.working_time import Holiday, Hours, WorkSchedule

NINE_TO_FIVE = Hours(time(9), time(17))
SHORT = Hours(time(9), time(13))
# Sunday to Thursday, with a short Thursday.
WEEK = {7: NINE_TO_FIVE, 1: NINE_TO_FIVE, 2: NINE_TO_FIVE, 3: NINE_TO_FIVE, 4: SHORT}
SUNDAY = date(2027, 3, 7)
WEDNESDAY, THURSDAY, FRIDAY = (SUNDAY + timedelta(days=n) for n in (3, 4, 5))


def holiday(first: date, last: date | None = None, *, half: bool = False) -> Holiday:
    return Holiday(first, last or first, half, f"Synthetic {first}", None)


def schedule(*holidays: Holiday, start: date = SUNDAY, end: date | None = None) -> WorkSchedule:
    """A week from Sunday, unless it says otherwise."""
    last = end or start + timedelta(days=6)
    return WorkSchedule(uuid.uuid7(), "Africa/Cairo", start, last, WEEK, holidays)


def test_a_week_without_holidays() -> None:
    days = list(schedule().days())
    assert [day.date for day in days] == [SUNDAY + timedelta(days=n) for n in range(7)]
    assert [day.kind for day in days] == [DayKind.WORKING] * 5 + [DayKind.DAY_OFF] * 2
    assert [day.hours for day in days] == [NINE_TO_FIVE] * 4 + [SHORT] + [None] * 2
    assert schedule().working_days() == Decimal(5)


@pytest.mark.parametrize(
    ("holidays", "kind", "worked"),
    [
        ([], DayKind.WORKING, "1"),
        ([holiday(WEDNESDAY)], DayKind.HOLIDAY, "0"),
        ([holiday(WEDNESDAY, half=True)], DayKind.HALF_HOLIDAY, "0.5"),
        # Any day of a longer one, from its first to its last.
        ([holiday(SUNDAY, THURSDAY)], DayKind.HOLIDAY, "0"),
        ([holiday(SUNDAY, WEDNESDAY)], DayKind.HOLIDAY, "0"),
        ([holiday(WEDNESDAY, THURSDAY)], DayKind.HOLIDAY, "0"),
        # A whole one beats half a one, whichever comes first.
        ([holiday(WEDNESDAY, half=True), holiday(SUNDAY, THURSDAY)], DayKind.HOLIDAY, "0"),
        ([holiday(SUNDAY, THURSDAY), holiday(WEDNESDAY, half=True)], DayKind.HOLIDAY, "0"),
        ([holiday(WEDNESDAY, half=True), holiday(WEDNESDAY, THURSDAY)], DayKind.HOLIDAY, "0"),
        ([holiday(SUNDAY), holiday(THURSDAY)], DayKind.WORKING, "1"),
    ],
)
def test_a_holiday_on_a_working_day(holidays: list[Holiday], kind: DayKind, worked: str) -> None:
    day = schedule(*holidays).day(WEDNESDAY)
    assert (day.kind, day.worked, day.hours) == (kind, Decimal(worked), NINE_TO_FIVE)


def test_a_holiday_on_a_day_off_takes_nothing() -> None:
    off = schedule(holiday(FRIDAY, half=True))
    day = off.day(FRIDAY)
    assert (day.kind, day.worked, day.hours) == (DayKind.DAY_OFF, Decimal(0), None)
    assert day.holiday == holiday(FRIDAY, half=True)
    assert off.working_days() == Decimal(5)


def test_overlapping_holidays_take_each_day_once() -> None:
    both = schedule(holiday(SUNDAY, WEDNESDAY), holiday(WEDNESDAY, THURSDAY))
    assert both.working_days() == Decimal(0)
    assert schedule(holiday(SUNDAY), holiday(WEDNESDAY, half=True)).working_days() == Decimal("3.5")


def test_one_day_is_a_period_too() -> None:
    assert schedule(start=SUNDAY, end=SUNDAY).working_days() == Decimal(1)
    assert schedule(start=FRIDAY, end=FRIDAY).working_days() == Decimal(0)


@pytest.mark.parametrize("outside", [SUNDAY - timedelta(days=1), SUNDAY + timedelta(days=7)])
def test_says_nothing_of_a_day_it_did_not_load(outside: date) -> None:
    """Its holidays weren't loaded, so an answer could be wrong."""
    with pytest.raises(ValueError, match="outside the schedule"):
        schedule().day(outside)
