"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.calendar.routers import days, events, holidays, work_calendars

ROUTERS = (days.router, events.router, work_calendars.router, holidays.router)
