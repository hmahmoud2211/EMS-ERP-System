"""Permissions of the `documents` module (PERMISSIONS §4.2, D-092).

Their descriptions are `permissions.documents.*` in the module's catalogs. A scope is matched
against the document's owner. `documents.view` opens internal documents; a confidential or
restricted one also needs its level's permission, over the same owner. Everyone reads their own.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "documents"

VIEW: Final = "documents.view"
CREATE: Final = "documents.create"
UPDATE: Final = "documents.update"
DELETE: Final = "documents.delete"
CONFIDENTIAL_VIEW: Final = "documents.confidential.view"
RESTRICTED_VIEW: Final = "documents.restricted.view"
FOLDERS_MANAGE: Final = "documents.folders.manage"
RETENTION_MANAGE: Final = "documents.retention.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE, scoped=False),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(CONFIDENTIAL_VIEW, sensitive=True),
    PermissionDefinition(RESTRICTED_VIEW, sensitive=True),
    PermissionDefinition(FOLDERS_MANAGE, scoped=False),
    PermissionDefinition(RETENTION_MANAGE, scoped=False),
)

MODULE_FLAG: Final = FeatureFlagDefinition("module.documents", default=False)
# Whether the organization's uploads wait for a malware scan before anyone can download them.
SCAN_FLAG: Final = FeatureFlagDefinition("documents.malware_scan", default=False)
