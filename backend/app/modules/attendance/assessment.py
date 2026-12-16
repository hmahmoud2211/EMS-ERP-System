"""What a recorded day came to (D-104): plain arithmetic over the plan it keeps and its stays, with
no database of its own.

- **Worked:** the time of every stay, less the shift's break for whoever was there for more than
  half of the shift. Time they were out during it counts towards the break first.
- **Late and early:** against the planned hours, and only on a whole working day: on half a holiday
  nobody says which half is worked, and half a day off moves the hours. Within the grace it counts
  as nothing, and beyond it, all of it counts. A stay that is over before the shift begins, or
  begins after it, changes neither.
- **Extra:** whatever was worked beyond the planned time, so staying on first makes up for being
  late. On a day off or a holiday, all of it. Nothing while no plan says what was expected.
- **Absent:** they were to work, and no stay touches the planned hours. Only once the day is closed.
- **On leave:** they were excused from the whole day, and didn't come. If they did, all of it is
  extra.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise
from typing import Final

from app.modules.attendance.enums import AttendanceStatus, DayPart
from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.plan import PlannedDay, planned_minutes
from app.modules.calendar.interface import DayKind

_NOTHING: Final = timedelta(0)


@dataclass(frozen=True, slots=True)
class Span:
    """A stay's times. Without an end, somebody is still there, or never checked out."""

    start: datetime
    end: datetime | None


@dataclass(frozen=True, slots=True)
class Grace:
    late_minutes: int = 0
    early_leave_minutes: int = 0


@dataclass(frozen=True, slots=True)
class Assessment:
    status: AttendanceStatus
    worked_minutes: int = 0
    late_minutes: int = 0
    early_leave_minutes: int = 0
    extra_minutes: int = 0


def expect(record: AttendanceRecord, day: PlannedDay) -> None:
    """Keeps the plan of the day in its record, as it is now."""
    work = day.work
    record.timezone = day.timezone
    record.day_kind = day.kind
    record.plan_source = day.source
    record.shift_id = work.shift.id if work is not None and work.shift is not None else None
    record.planned_starts_at = work.starts_at if work is not None else None
    record.planned_ends_at = work.ends_at if work is not None else None
    record.planned_break_minutes = work.break_minutes if work is not None else 0
    record.planned_work_mode = work.work_mode if work is not None else None
    record.planned_location_id = work.business_location_id if work is not None else None
    record.planned_minutes = planned_minutes(day)
    record.time_off = day.time_off


def assess(
    record: AttendanceRecord, stays: Sequence[Span], grace: Grace, *, closed: bool
) -> Assessment:
    """`stays` are those that count, in order of time."""
    start, end = record.planned_starts_at, record.planned_ends_at
    worked = _worked(record, stays)
    status = _status(record, stays, closed=closed)
    if start is None or end is None:
        planned = record.day_kind is not None
        return Assessment(status, worked, extra_minutes=worked if planned else 0)
    late = early = 0
    if record.day_kind == DayKind.WORKING and record.time_off is None:
        during = _during(stays, start, end)
        if during:
            late = _beyond(during[0].start - start, grace.late_minutes)
        if during and (left := during[-1].end) is not None:
            early = _beyond(end - left, grace.early_leave_minutes)
    extra = max(0, worked - record.planned_minutes)
    return Assessment(status, worked, late, early, extra)


def _status(record: AttendanceRecord, stays: Sequence[Span], *, closed: bool) -> AttendanceStatus:
    if any(stay.end is None for stay in stays):
        return AttendanceStatus.INCOMPLETE if closed else AttendanceStatus.OPEN
    start, end = record.planned_starts_at, record.planned_ends_at
    if not stays and record.time_off == DayPart.FULL:
        return AttendanceStatus.ON_LEAVE
    if start is None or end is None:
        return AttendanceStatus.PRESENT if stays else AttendanceStatus.OFF
    if closed and not _during(stays, start, end):
        return AttendanceStatus.ABSENT
    return AttendanceStatus.PRESENT if stays else AttendanceStatus.OFF


def _during(stays: Sequence[Span], start: datetime, end: datetime) -> list[Span]:
    """The stays that touch the planned hours."""
    return [each for each in stays if each.start < end and (each.end is None or each.end > start)]


def _worked(record: AttendanceRecord, stays: Sequence[Span]) -> int:
    present = sum((stay.end - stay.start for stay in stays if stay.end is not None), _NOTHING)
    start, end = record.planned_starts_at, record.planned_ends_at
    if start is not None and end is not None:
        during = [
            (max(stay.start, start), min(stay.end, end))
            for stay in _during(stays, start, end)
            if stay.end is not None
        ]
        there = sum((last - first for first, last in during), _NOTHING)
        if there * 2 > end - start:
            out = sum((later[0] - one[1] for one, later in pairwise(during)), _NOTHING)
            rest = timedelta(minutes=record.planned_break_minutes) - out
            present -= max(_NOTHING, rest)
    return _minutes(present)


def _beyond(difference: timedelta, grace: int) -> int:
    minutes = _minutes(difference)
    return minutes if minutes > grace else 0


def _minutes(of: timedelta) -> int:
    """Whole minutes, and never fewer than none."""
    return max(0, int(of.total_seconds() // 60))
