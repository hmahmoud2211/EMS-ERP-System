"""Attendance tables (DATABASE_SCHEMA §15, D-103, D-104)."""

from app.modules.attendance.models.assignments import (
    AssignedDays,
    ScheduleAssignment,
    ShiftAssignment,
)
from app.modules.attendance.models.records import AttendanceRecord, Stay
from app.modules.attendance.models.requests import (
    CORRECTION,
    OVERTIME,
    AttendanceCorrection,
    AttendanceRequest,
    CorrectionStay,
    OvertimeRequest,
)
from app.modules.attendance.models.schedules import Shift, WorkSchedule, WorkScheduleDay
from app.modules.attendance.models.settings import AttendanceSettings

__all__ = [
    "CORRECTION",
    "OVERTIME",
    "AssignedDays",
    "AttendanceCorrection",
    "AttendanceRecord",
    "AttendanceRequest",
    "AttendanceSettings",
    "CorrectionStay",
    "OvertimeRequest",
    "ScheduleAssignment",
    "Shift",
    "ShiftAssignment",
    "Stay",
    "WorkSchedule",
    "WorkScheduleDay",
]
