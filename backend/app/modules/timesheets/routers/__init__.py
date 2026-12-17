"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.timesheets.routers import (
    activity_codes,
    own_weeks,
    timesheet_settings,
    timesheets,
)

ROUTERS = (
    activity_codes.router,
    timesheet_settings.router,
    own_weeks.router,
    timesheets.router,
)
