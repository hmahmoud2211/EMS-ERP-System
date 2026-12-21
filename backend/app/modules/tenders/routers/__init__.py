"""Routers of the tenders module, mounted under /api/v1."""

from app.modules.tenders.routers import actions, deadlines, tenders

ROUTERS = (tenders.router, actions.router, deadlines.router)
