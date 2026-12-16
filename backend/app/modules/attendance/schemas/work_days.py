"""Schemas for what an employee is to work, day by day (D-103)."""

from datetime import date, datetime

from app.modules.attendance.enums import PlanSource, WorkMode
from app.modules.attendance.schemas.shifts import ShiftSummary
from app.modules.calendar.interface import DayKind
from app.modules.employees.interface import EmployeeSummary
from app.modules.organizations.interface import BusinessLocationSummary
from app.shared.schemas.base import ResponseSchema
from app.shared.schemas.fields import ClockTime


class DayHoliday(ResponseSchema):
    name_en: str | None
    name_ar: str | None
    is_half_day: bool


class DayWork(ResponseSchema):
    """`start_time` and `end_time` are in `timezone`. An end that isn't later is the next day's."""

    start_time: ClockTime
    end_time: ClockTime
    timezone: str
    starts_at: datetime
    ends_at: datetime
    break_minutes: int
    work_mode: WorkMode
    # Null: at their branch, or remote.
    business_location: BusinessLocationSummary | None
    # Null: the hours of the work calendar.
    shift: ShiftSummary | None


class WorkDay(ResponseSchema):
    """`kind` and `source` are null while nothing says: no schedule, and no work calendar."""

    date: date
    kind: DayKind | None
    source: PlanSource | None
    # Null on a day off and on a whole holiday. On half a holiday, the hours of the whole day.
    work: DayWork | None
    # Of the employee's work calendar, also when they work through it.
    holiday: DayHoliday | None


class EmployeeWorkDays(ResponseSchema):
    """Only the days they are employed, so none may be left."""

    employee: EmployeeSummary
    days: list[WorkDay]
