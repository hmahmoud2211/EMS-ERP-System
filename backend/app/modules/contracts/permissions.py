"""Permissions of the `contracts` module (PERMISSIONS §4.3, D-130).

Their descriptions are `permissions.contracts.*` in the module's catalogs. A contract is its
owner's: a scope reaches the contracts of the people in it, and allows changing those too.
Approving is the workflow's, routed by its resolvers: no permission of the module grants it.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "contracts"

VIEW: Final = "contracts.view"
# Converting an accepted quotation or an awarded tender.
CREATE: Final = "contracts.create"
# Its terms, milestones, guarantees, and documents; sending it for approval; signing, completing,
# and terminating it.
UPDATE: Final = "contracts.update"
# One never approved, such as one converted by mistake.
DELETE: Final = "contracts.delete"
# The expected cost and margin, and the cost estimates of variations.
FINANCIALS_VIEW: Final = "contracts.financials.view"
# Raising, estimating, and sending variation orders for internal approval.
VARIATIONS_MANAGE: Final = "contracts.variations.manage"
# The customer's answer to a variation, which amends the contract.
AMENDMENTS_MANAGE: Final = "contracts.amendments.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(FINANCIALS_VIEW, sensitive=True),
    PermissionDefinition(VARIATIONS_MANAGE),
    PermissionDefinition(AMENDMENTS_MANAGE),
)

# Off until the owner signs Phase 4 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.contracts", default=False)
