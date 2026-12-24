"""Permissions of the `inventory` module (PERMISSIONS §4.4, D-161, D-162).

Their descriptions are `permissions.inventory.*` in the module's catalogs. The product catalogue is
the whole organization's: `inventory.view` at any scope reads all of it, and changing it needs an
organization-wide grant. Stock is its warehouses': a branch's grant reaches the branch's own, and
a department's or one's own reaches none (D-162).
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "inventory"

VIEW: Final = "inventory.view"
# Products, and the categories, manufacturers, and units they are chosen from.
PRODUCTS_MANAGE: Final = "inventory.products.manage"

# Warehouses and their bins.
WAREHOUSES_MANAGE: Final = "inventory.warehouses.manage"
# Receipts, issues, transfers, and returns.
MOVES_CREATE: Final = "inventory.moves.create"
# What stock cost. Without it, costs are left out, and a receipt can't state one.
VALUATION_VIEW: Final = "inventory.valuation.view"

# Keeping stock for something, and letting it go.
RESERVATIONS_MANAGE: Final = "inventory.reservations.manage"
COUNTS_MANAGE: Final = "inventory.counts.manage"
# What somebody else asked for (SoD-08). Whoever moves stock may ask.
ADJUSTMENTS_APPROVE: Final = "inventory.adjustments.approve"
NEGATIVE_STOCK_APPROVE: Final = "inventory.negative_stock.approve"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(PRODUCTS_MANAGE),
    PermissionDefinition(WAREHOUSES_MANAGE),
    PermissionDefinition(MOVES_CREATE),
    PermissionDefinition(VALUATION_VIEW, sensitive=True),
    PermissionDefinition(RESERVATIONS_MANAGE),
    PermissionDefinition(COUNTS_MANAGE),
    PermissionDefinition(ADJUSTMENTS_APPROVE, sensitive=True),
    PermissionDefinition(NEGATIVE_STOCK_APPROVE, sensitive=True),
)

# Off until the owner signs Phase 6 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.inventory", default=False)
# Off unless the organization turns it on: whether an approved exception lets stock go below zero.
NEGATIVE_STOCK_FLAG: Final = FeatureFlagDefinition(
    "inventory.negative_stock_exceptions", default=False
)
