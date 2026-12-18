"""Routers of the sales module, mounted under /api/v1."""

from app.modules.sales.routers import actions, boq, pdfs, quotations

ROUTERS = (quotations.router, actions.router, boq.router, pdfs.router)
