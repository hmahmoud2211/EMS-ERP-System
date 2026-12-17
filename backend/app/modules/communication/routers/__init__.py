"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.communication.routers import announcements

ROUTERS = (announcements.router,)
