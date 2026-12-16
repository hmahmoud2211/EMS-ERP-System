"""How a day, its record, and its stays read in a response (D-103, D-104): conversions only, with
what they name loaded by `day_views`."""

import uuid
from collections.abc import Mapping, Sequence
from typing import Any
from zoneinfo import ZoneInfo

from app.modules.attendance.enums import AttendanceStatus, DayPart, PlanSource, WorkMode
from app.modules.attendance.models import AttendanceRecord, Shift, Stay
from app.modules.attendance.plan import PlannedDay, Work
from app.modules.attendance.schemas.days import DayAttendance, StayRead
from app.modules.attendance.schemas.work_days import DayHoliday, DayWork
from app.modules.calendar.interface import DayKind
from app.modules.organizations.interface import BusinessLocationSummary
from app.shared.schemas.fields import clock

type Locations = Mapping[uuid.UUID | None, BusinessLocationSummary]


def kept_plan(
    record: AttendanceRecord, shifts: Mapping[uuid.UUID, Shift], now: PlannedDay
) -> PlannedDay:
    """What they were to work when the day was recorded. Its holiday is the calendar's of now."""
    work = None
    if (
        record.planned_starts_at is not None
        and record.planned_ends_at is not None
        and record.planned_work_mode is not None
    ):
        work = Work(
            record.planned_starts_at,
            record.planned_ends_at,
            record.planned_break_minutes,
            WorkMode(record.planned_work_mode),
            record.planned_location_id,
            shifts[record.shift_id] if record.shift_id is not None else None,
        )
    return PlannedDay(
        record.work_date,
        record.timezone,
        DayKind(record.day_kind) if record.day_kind is not None else None,
        PlanSource(record.plan_source) if record.plan_source is not None else None,
        work,
        now.holiday,
        DayPart(record.time_off) if record.time_off is not None else None,
    )


def work_day(day: PlannedDay, locations: Locations) -> dict[str, Any]:
    """The fields of a `WorkDay`."""
    return {
        "date": day.date,
        "kind": day.kind,
        "source": day.source,
        "work": _work(day.work, day.timezone, locations) if day.work is not None else None,
        "holiday": DayHoliday.model_validate(day.holiday) if day.holiday else None,
        "time_off": day.time_off,
    }


def _work(work: Work, timezone: str, locations: Locations) -> DayWork:
    zone = ZoneInfo(timezone)
    return DayWork.model_validate(
        {
            "start_time": clock(work.starts_at.astimezone(zone).time()),
            "end_time": clock(work.ends_at.astimezone(zone).time()),
            "timezone": timezone,
            "starts_at": work.starts_at,
            "ends_at": work.ends_at,
            "break_minutes": work.break_minutes,
            "work_mode": work.work_mode,
            "business_location": locations.get(work.business_location_id),
            "shift": work.shift,
        }
    )


def attendance(
    record: AttendanceRecord, stays: Sequence[Stay], approved: int, locations: Locations
) -> DayAttendance:
    return DayAttendance(
        status=AttendanceStatus(record.status),
        is_closed=record.closed_at is not None,
        worked_minutes=record.worked_minutes,
        late_minutes=record.late_minutes,
        early_leave_minutes=record.early_leave_minutes,
        extra_minutes=record.extra_minutes,
        overtime_minutes=counted_overtime(record, approved),
        stays=[stay_read(stay, locations) for stay in stays],
    )


def counted_overtime(record: AttendanceRecord, approved: int) -> int:
    """What was approved, as far as it was worked beyond the plan."""
    return min(approved, record.extra_minutes)


def stay_read(stay: Stay, locations: Locations) -> StayRead:
    fields = {name: getattr(stay, name) for name in StayRead.model_fields if hasattr(stay, name)}
    return StayRead.model_validate(
        fields | {"business_location": locations.get(stay.business_location_id)}
    )
