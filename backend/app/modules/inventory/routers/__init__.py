"""Routers of the inventory module, mounted under /api/v1."""

from app.modules.inventory.routers import categories, manufacturers, products, units

ROUTERS = (products.router, categories.router, manufacturers.router, units.router)
