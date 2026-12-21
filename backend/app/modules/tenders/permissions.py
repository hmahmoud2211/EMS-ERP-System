"""Permissions of the `tenders` module (PERMISSIONS §4.3, D-129).

Their descriptions are `permissions.tenders.*` in the module's catalogs. A tender is its owner's: a
scope reaches the tenders of the people in it, and allows changing those too.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "tenders"

VIEW: Final = "tenders.view"
CREATE: Final = "tenders.create"
# Also its deadlines, its offers, not bidding, and the issuer cancelling it.
UPDATE: Final = "tenders.update"
DELETE: Final = "tenders.delete"
# Handing it in, and writing down whether it was won: what commits the organization.
SUBMIT: Final = "tenders.submit"
# Linking documents of the library to it, and taking them off.
DOCUMENTS_MANAGE: Final = "tenders.documents.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(SUBMIT),
    PermissionDefinition(DOCUMENTS_MANAGE),
)

# Off until the owner signs Phase 4 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.tenders", default=False)
