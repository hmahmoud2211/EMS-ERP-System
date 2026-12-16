"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.attendance.routers import (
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
)
