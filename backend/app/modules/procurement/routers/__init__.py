"""Routers of the procurement module, mounted under /api/v1."""

from app.modules.procurement.routers import (
    bank_accounts,
    categories,
    contacts,
    prices,
    suppliers,
)

ROUTERS = (
    suppliers.router,
    contacts.router,
    categories.router,
    prices.router,
    bank_accounts.router,
)
