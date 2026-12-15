"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.finance.routers import (
    account_roles,
    accounts,
    entries,
    exchange_rates,
    fiscal_years,
    journals,
    reference,
)

ROUTERS = (
    accounts.router,
    account_roles.router,
    journals.router,
    fiscal_years.router,
    exchange_rates.router,
    entries.router,
    reference.router,
)
