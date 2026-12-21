"""Routers of the contracts module, mounted under /api/v1."""

from app.modules.contracts.routers import (
    actions,
    contracts,
    terms,
    variation_actions,
    variations,
)

ROUTERS = (
    contracts.router,
    actions.router,
    terms.router,
    variations.router,
    variation_actions.router,
)
