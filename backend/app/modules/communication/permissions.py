"""Permissions of the `communication` module (PERMISSIONS §4.3, D-111).

Their descriptions are `permissions.communication.*` in the module's catalogs. Every employee reads
announcements through the `employee` template, and only those meant for them. Whoever publishes
reaches the departments in their scope, and the whole organization with an organization-wide one.
Discussions and direct messages bring their own permissions (Phase 9).
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "communication"

VIEW: Final = "communication.announcements.view"
PUBLISH: Final = "communication.announcements.publish"

PERMISSIONS: Final = (
    # The audience decides who reads one, not a scope.
    PermissionDefinition(VIEW, scoped=False),
    PermissionDefinition(PUBLISH),
)

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.communication", default=False)
