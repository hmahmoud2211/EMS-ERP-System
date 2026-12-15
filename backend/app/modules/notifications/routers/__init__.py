"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.notifications.routers import devices, live, notifications, preferences, types

ROUTERS = (
    notifications.router,
    preferences.router,
    types.router,
    devices.router,
    live.router,
)
