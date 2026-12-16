"""What a recorded day comes to (D-104): no database.

The shift is 08:00 to 16:00 in Cairo, with a break of an hour, unless a test says otherwise.
"""

from datetime import date
from typing import Any, Final

import pytest

from app.modules.attendance.assessment import Assessment, Grace, Span, assess, expect
from app.modules.attendance.enums import AttendanceStatus, DayPart, PlanSource, WorkMode
from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.plan import PlannedDay, Work
from app.modules.attendance.tests.support import SUNDAY, at
from app.modules.calendar.interface import DayKind

OPEN, PRESENT, INCOMPLETE, ABSENT, ON_LEAVE, OFF = AttendanceStatus
NO_GRACE: Final = Grace()
CAIRO: Final = "Africa/Cairo"


def recorded(
    kind: DayKind | None = DayKind.WORKING,
    hours: tuple[str, str] | None = ("0 08:00", "0 16:00"),
    time_off: DayPart | None = None,
) -> AttendanceRecord:
    work = None
    if hours is not None:
        work = Work(at(hours[0]), at(hours[1]), 60, WorkMode.OFFICE, None, None)
    source = PlanSource.SCHEDULE if kind is not None else None
    record = AttendanceRecord(work_date=SUNDAY)
    expect(record, PlannedDay(SUNDAY, CAIRO, kind, source, work, None, time_off))
    return record


def stays(*times: tuple[str, str | None]) -> list[Span]:
    return [Span(at(start), at(end) if end is not None else None) for start, end in times]


def came_to(
    record: AttendanceRecord,
    *times: tuple[str, str | None],
    grace: Grace = NO_GRACE,
    closed: bool = True,
) -> Assessment:
    return assess(record, stays(*times), grace, closed=closed)


def test_a_record_keeps_the_plan() -> None:
    record = recorded()
    assert (record.day_kind, record.plan_source, record.timezone) == ("working", "schedule", CAIRO)
    assert (record.planned_starts_at, record.planned_ends_at) == (at("0 08:00"), at("0 16:00"))
    assert (record.planned_break_minutes, record.planned_minutes) == (60, 420)
    assert (record.planned_work_mode, record.shift_id) == ("office", None)
    assert recorded(DayKind.HALF_HOLIDAY).planned_minutes == 210
    off = recorded(DayKind.DAY_OFF, None)
    assert (off.planned_minutes, off.planned_starts_at, off.planned_work_mode) == (0, None, None)


@pytest.mark.parametrize(
    ("times", "expected"),
    [
        ([("0 08:00", "0 16:00")], (420, 0, 0, 0)),
        # Late, and gone early.
        ([("0 08:10", "0 15:45")], (395, 10, 15, 0)),
        # Early, and staying on: an hour and a half beyond the plan.
        ([("0 07:30", "0 17:00")], (510, 0, 0, 90)),
        # Staying on makes up for being late before it is extra.
        ([("0 09:00", "0 17:30")], (450, 60, 0, 30)),
        # Out for the break, and for longer than the break.
        ([("0 08:00", "0 12:00"), ("0 13:00", "0 16:00")], (420, 0, 0, 0)),
        ([("0 08:00", "0 12:00"), ("0 12:20", "0 16:00")], (420, 0, 0, 0)),
        ([("0 08:00", "0 12:00"), ("0 14:00", "0 16:00")], (360, 0, 0, 0)),
        # Half of the shift or less: no break is taken off.
        ([("0 08:00", "0 12:00")], (240, 0, 240, 0)),
        ([("0 08:00", "0 12:02")], (182, 0, 238, 0)),
        # Called back in the evening: the hours between aren't a break.
        ([("0 08:00", "0 16:00"), ("0 20:00", "0 22:00")], (540, 0, 0, 120)),
        # Only before the shift, or only after it: not there at all during it.
        ([("0 05:00", "0 07:00")], (120, 0, 0, 0)),
        ([("0 16:00", "0 18:00")], (120, 0, 0, 0)),
        # In before the shift, out again, and late for it.
        ([("0 06:00", "0 07:00"), ("0 08:30", "0 16:00")], (450, 30, 0, 30)),
        # Seconds don't count.
        ([("0 08:00", None)], (0, 0, 0, 0)),
    ],
)
def test_a_working_day(
    times: list[tuple[str, str | None]], expected: tuple[int, int, int, int]
) -> None:
    result = came_to(recorded(), *times)
    assert expected == (
        result.worked_minutes,
        result.late_minutes,
        result.early_leave_minutes,
        result.extra_minutes,
    )


@pytest.mark.parametrize(
    ("start", "end", "late", "early"),
    [
        ("0 08:15", "0 15:50", 0, 0),
        ("0 08:16", "0 15:50", 16, 0),
        ("0 08:15", "0 15:49", 0, 11),
    ],
)
def test_beyond_the_grace_all_of_it_counts(start: str, end: str, late: int, early: int) -> None:
    result = came_to(recorded(), (start, end), grace=Grace(15, 10))
    assert (result.late_minutes, result.early_leave_minutes) == (late, early)


def test_part_of_a_minute_is_none() -> None:
    record = recorded()
    start, end = stays(("0 08:00", "0 16:00"))[0].start, at("0 16:00")
    late = Span(start.replace(second=59), end)
    assert assess(record, [late], NO_GRACE, closed=True).late_minutes == 0


@pytest.mark.parametrize(
    ("times", "closed", "status"),
    [
        ([("0 08:00", "0 16:00")], False, PRESENT),
        ([("0 08:00", "0 16:00")], True, PRESENT),
        ([("0 08:00", None)], False, OPEN),
        ([("0 08:00", None)], True, INCOMPLETE),
        ([("0 08:00", "0 12:00"), ("0 13:00", None)], True, INCOMPLETE),
        # Nothing yet, and then nothing at all.
        ([], False, OFF),
        ([], True, ABSENT),
        # They came for something else, and not for the shift.
        ([("0 18:00", "0 20:00")], False, PRESENT),
        ([("0 18:00", "0 20:00")], True, ABSENT),
        # Gone just when it began, and back just when it ended.
        ([("0 06:00", "0 08:00")], True, ABSENT),
        ([("0 16:00", "0 18:00")], True, ABSENT),
    ],
)
def test_the_status_of_a_working_day(
    times: list[tuple[str, str | None]], closed: bool, status: AttendanceStatus
) -> None:
    assert came_to(recorded(), *times, closed=closed).status is status


@pytest.mark.parametrize("kind", [DayKind.DAY_OFF, DayKind.HOLIDAY, None])
def test_a_day_with_nothing_to_work(kind: DayKind | None) -> None:
    """All of it is extra, unless nothing says what was expected."""
    record = recorded(kind, None)
    assert came_to(record) == Assessment(OFF)
    worked: dict[str, Any] = {"worked_minutes": 120}
    extra = 120 if kind is not None else 0
    assert came_to(record, ("0 10:00", "0 12:00")) == Assessment(
        PRESENT, **worked, extra_minutes=extra
    )


def test_half_a_holiday() -> None:
    """Nobody says which half is worked, so nobody is late for it or leaves early."""
    record = recorded(DayKind.HALF_HOLIDAY)
    assert came_to(record, ("0 11:00", "0 14:30")) == Assessment(PRESENT, worked_minutes=210)
    whole = came_to(record, ("0 08:00", "0 16:00"))
    assert (whole.worked_minutes, whole.extra_minutes) == (420, 210)
    assert came_to(record).status is ABSENT


def test_a_night_shift() -> None:
    record = recorded(hours=("0 22:00", "1 06:00"))
    result = came_to(record, ("0 22:05", "1 06:30"))
    assert (result.late_minutes, result.worked_minutes, result.extra_minutes) == (5, 445, 25)
    assert record.work_date == date(2027, 3, 7)


def test_a_whole_day_off() -> None:
    """They were excused, so not coming is leave, and coming anyway is all extra."""
    record = recorded(hours=None, time_off=DayPart.FULL)
    assert record.time_off == "full"
    assert came_to(record) == Assessment(ON_LEAVE)
    assert came_to(record, closed=False) == Assessment(ON_LEAVE)
    came = came_to(record, ("0 10:00", "0 12:00"))
    assert came == Assessment(PRESENT, worked_minutes=120, extra_minutes=120)


@pytest.mark.parametrize("part", [DayPart.MORNING, DayPart.AFTERNOON])
def test_half_a_day_off(part: DayPart) -> None:
    """Half of the hours are to be worked. When, nobody says, so nobody is late or leaves early."""
    record = recorded(time_off=part)
    assert record.planned_minutes == 210
    assert came_to(record, ("0 12:00", "0 16:00")) == Assessment(
        PRESENT, worked_minutes=240, extra_minutes=30
    )
    # The other half was to be worked.
    assert came_to(record).status is ABSENT
