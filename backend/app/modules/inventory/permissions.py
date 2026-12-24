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

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(PRODUCTS_MANAGE),
    PermissionDefinition(WAREHOUSES_MANAGE),
    PermissionDefinition(MOVES_CREATE),
    PermissionDefinition(VALUATION_VIEW, sensitive=True),
)

# Off until the owner signs Phase 6 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.inventory", default=False)
