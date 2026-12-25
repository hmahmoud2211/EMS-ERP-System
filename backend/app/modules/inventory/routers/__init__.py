"""Routers of the inventory module, mounted under /api/v1."""

from app.modules.inventory.routers import (
    adjustments,
    categories,
    counts,
    imports,
    manufacturers,
    negative_stock,
    products,
    reorder_rules,
    reservations,
    stock,
    stock_operations,
    storage_locations,
    units,
    warehouses,
)

ROUTERS = (
    products.router,
    imports.router,
    categories.router,
    manufacturers.router,
    units.router,
    warehouses.router,
    storage_locations.router,
    stock_operations.router,
    stock.router,
    reservations.router,
    adjustments.router,
    negative_stock.router,
    counts.router,
    reorder_rules.router,
)
