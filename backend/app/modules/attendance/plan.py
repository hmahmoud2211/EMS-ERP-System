"""What an employee is to work on each day (D-103): plain arithmetic over what `services/plans`
loaded, with no database of its own.

A shift given for the day comes first, then the schedule in force, then the work calendar of their
branch. Without any of them nothing says, and nothing is guessed. Time off, such as approved leave,
then takes the day, or half of it, out of what was found (D-107).
"""

import uuid
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.modules.attendance.enums import DayPart, PlanSource, WorkMode
from app.modules.attendance.models import ScheduleAssignment, Shift, ShiftAssignment, WorkSchedule
from app.modules.calendar.interface import DayKind, Holiday
from app.modules.calendar.interface import WorkSchedule as CalendarDays


@dataclass(frozen=True, slots=True)
class ScheduledShift:
    """A day of a schedule's cycle that is worked."""

    day: int
    shift: Shift
    work_mode: WorkMode


@dataclass(frozen=True, slots=True)
class Work:
    """When and where a day is worked. The times are UTC."""

    starts_at: datetime
    ends_at: datetime
    break_minutes: int
    work_mode: WorkMode
    # Null: their branch's, or at home.
    business_location_id: uuid.UUID | None
    # Null: the hours are the work calendar's.
    shift: Shift | None


@dataclass(frozen=True, slots=True)
class PlannedDay:
    date: date
    # Where the day is lived: the schedule's, the work calendar's, or the organization's.
    timezone: str
    # None while nothing says.
    kind: DayKind | None
    source: PlanSource | None
    # None on a day off, a whole holiday, or a whole day of time off. On half of either, the hours
    # of the whole day.
    work: Work | None
    # Of the employee's work calendar, also when they work through it.
    holiday: Holiday | None
    # What they are excused from.
    time_off: DayPart | None = None


def planned_minutes(day: PlannedDay) -> int:
    """Without the break, and half of it on half a holiday or half a day off. None to work: 0."""
    if day.work is None:
        return 0
    length = int((day.work.ends_at - day.work.starts_at).total_seconds()) // 60
    whole = max(0, length - day.work.break_minutes)
    is_half = day.kind is DayKind.HALF_HOLIDAY or day.time_off is not None
    return whole // 2 if is_half else whole


@dataclass(frozen=True, slots=True)
class GivenSchedule:
    assignment: ScheduleAssignment
    schedule: WorkSchedule
    # By the day of the cycle.
    days: Mapping[int, ScheduledShift]


@dataclass(frozen=True, slots=True)
class GivenShift:
    assignment: ShiftAssignment
    shift: Shift | None


@dataclass(frozen=True, slots=True)
class Roster:
    """What decides one employee's days."""

    calendar: CalendarDays | None
    # The organization's, for when neither the schedule nor a calendar names one.
    timezone: str
    schedules: Sequence[GivenSchedule]
    shifts: Sequence[GivenShift]
    time_off: Mapping[date, DayPart] = field(default_factory=dict)

    def days(self, start: date, end: date) -> Iterator[PlannedDay]:
        for offset in range((end - start).days + 1):
            yield self.day(start + timedelta(days=offset))

    def day(self, on: date) -> PlannedDay:
        planned, part = self._planned(on), self.time_off.get(on)
        if part is DayPart.FULL:
            return replace(planned, work=None, time_off=part)
        return replace(planned, time_off=part)

    def _planned(self, on: date) -> PlannedDay:
        in_calendar = self.calendar.day(on) if self.calendar is not None else None
        holiday = in_calendar.holiday if in_calendar is not None else None
        schedule = next((each for each in self.schedules if _covers(each.assignment, on)), None)
        given = next((each for each in self.shifts if _covers(each.assignment, on)), None)
        if given is not None:
            return self._given(on, given, schedule, holiday)
        if schedule is not None:
            return self._scheduled(on, schedule, holiday)
        timezone = self._timezone(None)
        if in_calendar is None:
            return PlannedDay(on, timezone, None, None, None, holiday)
        work = None
        if in_calendar.hours is not None and in_calendar.worked:
            hours = in_calendar.hours
            times = _times(on, hours.start_time, hours.end_time, timezone)
            work = Work(*times, 0, WorkMode.OFFICE, None, None)
        return PlannedDay(on, timezone, in_calendar.kind, PlanSource.CALENDAR, work, holiday)

    def _given(
        self, on: date, given: GivenShift, schedule: GivenSchedule | None, holiday: Holiday | None
    ) -> PlannedDay:
        """Worked on a holiday too: somebody asked for it."""
        timezone = self._timezone(schedule)
        if given.shift is None or given.assignment.work_mode is None:
            return PlannedDay(on, timezone, DayKind.DAY_OFF, PlanSource.SHIFT, None, holiday)
        place = given.assignment.business_location_id
        if place is None and schedule is not None:
            place = schedule.assignment.business_location_id
        mode = WorkMode(given.assignment.work_mode)
        work = _work(on, given.shift, mode, place, timezone)
        return PlannedDay(on, timezone, DayKind.WORKING, PlanSource.SHIFT, work, holiday)

    def _scheduled(self, on: date, given: GivenSchedule, holiday: Holiday | None) -> PlannedDay:
        timezone = self._timezone(given)
        day = given.days.get(given.schedule.day_on(on, given.assignment.cycle_offset))
        if day is None:
            return PlannedDay(on, timezone, DayKind.DAY_OFF, PlanSource.SCHEDULE, None, holiday)
        kind = DayKind.WORKING
        if holiday is not None and given.schedule.follows_holidays:
            kind = DayKind.HALF_HOLIDAY if holiday.is_half_day else DayKind.HOLIDAY
        work = None
        if kind is not DayKind.HOLIDAY:
            place = given.assignment.business_location_id
            work = _work(on, day.shift, day.work_mode, place, timezone)
        return PlannedDay(on, timezone, kind, PlanSource.SCHEDULE, work, holiday)

    def _timezone(self, given: GivenSchedule | None) -> str:
        if given is not None and given.schedule.timezone is not None:
            return given.schedule.timezone
        return self.calendar.timezone if self.calendar is not None else self.timezone


def _covers(assignment: ScheduleAssignment | ShiftAssignment, on: date) -> bool:
    return assignment.starts_on <= on and (assignment.ends_on is None or on <= assignment.ends_on)


def _work(on: date, shift: Shift, mode: WorkMode, place: uuid.UUID | None, timezone: str) -> Work:
    return Work(
        *_times(on, shift.start_time, shift.end_time, timezone),
        break_minutes=shift.break_minutes,
        work_mode=mode,
        business_location_id=None if mode is WorkMode.REMOTE else place,
        shift=shift,
    )


def _times(on: date, start: time, end: time, timezone: str) -> tuple[datetime, datetime]:
    """In UTC. An end that isn't later than the start is the next day's."""
    zone = ZoneInfo(timezone)
    last = on + timedelta(days=1) if end <= start else on
    starts_at = datetime.combine(on, start, tzinfo=zone)
    return starts_at.astimezone(UTC), datetime.combine(last, end, tzinfo=zone).astimezone(UTC)
