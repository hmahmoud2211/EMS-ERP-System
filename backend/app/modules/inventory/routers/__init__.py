"""Routers of the inventory module, mounted under /api/v1."""

from app.modules.inventory.routers import (
    categories,
    manufacturers,
    products,
    stock,
    stock_operations,
    storage_locations,
    units,
    warehouses,
)

ROUTERS = (
    products.router,
    categories.router,
    manufacturers.router,
    units.router,
    warehouses.router,
    storage_locations.router,
    stock_operations.router,
    stock.router,
)
