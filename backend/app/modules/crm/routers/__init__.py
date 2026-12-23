"""Routers of the CRM module, mounted under /api/v1."""

from app.modules.crm.routers import (
    activities,
    catalogs,
    contacts,
    customers,
    imports,
    leads,
    opportunities,
    stages,
)

ROUTERS = (
    customers.router,
    contacts.router,
    imports.router,
    leads.router,
    opportunities.router,
    activities.router,
    stages.router,
    catalogs.segments,
    catalogs.sources,
    catalogs.lost_reasons,
)
