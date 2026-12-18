"""Permissions of the `sales` module (PERMISSIONS §4.3, D-126).

Their descriptions are `permissions.sales.*` in the module's catalogs. A quotation is its owner's:
a scope reaches the quotations of the people in it, and allows changing those too.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "sales"

VIEW: Final = "sales.view"
CREATE: Final = "sales.create"
# Also the bill of quantities, a new revision, sending one for approval, and the customer's answer.
UPDATE: Final = "sales.update"
DELETE: Final = "sales.delete"
# What the lines cost, and the margin: never in what the customer receives.
COST_VIEW: Final = "sales.quotations.cost_view"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(COST_VIEW, sensitive=True),
)

# Off until the owner signs Phase 4 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.sales", default=False)
