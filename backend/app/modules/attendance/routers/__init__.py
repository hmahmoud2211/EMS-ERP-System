"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.attendance.routers import (
    attendance_days,
    attendance_settings,
    corrections,
    entries,
    overtime,
    own_attendance,
    schedule_assignments,
    shift_assignments,
    shifts,
    work_days,
    work_schedules,
)

ROUTERS = (
    shifts.router,
    work_schedules.router,
    schedule_assignments.router,
    shift_assignments.router,
    work_days.router,
    own_attendance.router,
    attendance_days.router,
    corrections.router,
    entries.router,
    overtime.router,
    attendance_settings.router,
)
