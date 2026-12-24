"""Permissions of the `inventory` module (PERMISSIONS §4.4, D-161).

Their descriptions are `permissions.inventory.*` in the module's catalogs. The product catalogue is
the whole organization's: `inventory.view` at any scope reads all of it, and changing it needs an
organization-wide grant. Stock comes with P6-02, where a branch's grant reaches its warehouses.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "inventory"

VIEW: Final = "inventory.view"
# Products, and the categories, manufacturers, and units they are chosen from.
PRODUCTS_MANAGE: Final = "inventory.products.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(PRODUCTS_MANAGE),
)

# Off until the owner signs Phase 6 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.inventory", default=False)
