"""Schemas for what was worked, day by day (D-104)."""

import uuid
from datetime import datetime
from typing import Annotated, Final

from pydantic import Field

from app.modules.attendance.enums import (
    AttendanceStatus,
    CheckMethod,
    LocationUse,
    PlaceResult,
    WorkMode,
)
from app.modules.attendance.schemas.work_days import WorkDay
from app.modules.employees.interface import EmployeeSummary
from app.modules.organizations.interface import BusinessLocationSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day
from app.shared.schemas.money import PlainDecimal

RECALCULATED_EMPLOYEES: Final = 100
RECALCULATED_DAYS: Final = 31


class StayRead(ResponseSchema):
    """From a check-in to its check-out. `*_received_at` is later than the time itself when the
    phone had no connection then. `*_place` is null while the location check is off, and for
    remote work."""

    id: uuid.UUID
    check_in_at: datetime
    check_out_at: datetime | None
    check_in_received_at: datetime
    check_out_received_at: datetime | None
    check_in_method: CheckMethod
    check_out_method: CheckMethod | None
    work_mode: WorkMode
    business_location: BusinessLocationSummary | None
    check_in_place: PlaceResult | None
    check_out_place: PlaceResult | None
    # To the nearest business location, when outside all of them.
    check_in_distance_meters: int | None
    check_out_distance_meters: int | None


class DayAttendance(ResponseSchema):
    """As it stands: until the day is closed, every check-in and check-out may change it."""

    status: AttendanceStatus
    is_closed: bool
    worked_minutes: int
    # Against the planned hours, beyond the organization's grace.
    late_minutes: int
    early_leave_minutes: int
    # Worked beyond what was planned, and how much of it was approved as overtime.
    extra_minutes: int
    overtime_minutes: int
    stays: list[StayRead]


class AttendanceDay(WorkDay):
    """What they were to work, as it was when the day was recorded, and what they did."""

    # Null: nothing was recorded.
    attendance: DayAttendance | None


class EmployeeAttendanceDays(ResponseSchema):
    """Only the days they are employed, so none may be left."""

    employee: EmployeeSummary
    days: list[AttendanceDay]


class AttendanceNow(ResponseSchema):
    """Where one's own day stands."""

    # The day they are checked in on, or else the one a check-in now would count for. Null when
    # they aren't employed that day.
    day: AttendanceDay | None
    # Without a check-out yet. Null: they aren't checked in.
    open_stay: StayRead | None
    can_check_in: bool
    # What the app asks of the device at a check-in now. Nothing is asked at any other time.
    location_check: LocationUse


class AttendanceBoardItem(ResponseSchema):
    employee: EmployeeSummary
    day: AttendanceDay


class AttendanceReportItem(ResponseSchema):
    """One employee's days of the period, added up. Minutes are whole and never negative."""

    employee: EmployeeSummary
    # Days with something to work, recorded or not, and what they come to without the breaks.
    planned_days: int
    planned_minutes: int
    # Days they came.
    attended_days: int
    absent_days: int
    # Days of leave that would have been worked: half a day counts as 0.5.
    leave_days: PlainDecimal
    # They came and never checked out. A correction completes such a day.
    incomplete_days: int
    # They were to work, the day is over, and nothing was recorded.
    unrecorded_days: int
    worked_minutes: int
    late_days: int
    late_minutes: int
    early_leave_days: int
    early_leave_minutes: int
    extra_minutes: int
    overtime_minutes: int


class AttendanceDaysRecalculate(RequestSchema):
    employee_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=RECALCULATED_EMPLOYEES)]
    start_date: Day
    end_date: Day = Field(description=f"At most {RECALCULATED_DAYS} days in all")


class AttendanceDaysRecalculated(ResponseSchema):
    # How many recorded days have another plan or another result now.
    changed_days: int
