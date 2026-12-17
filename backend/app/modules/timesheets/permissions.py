"""Permissions of the `timesheets` module (PERMISSIONS §4.3, D-109).

Their descriptions are `permissions.timesheets.*` in the module's catalogs. One's own sheets, and
the activity codes to fill them in with, need no permission (PERMISSIONS §6.2).

`timesheets.export` is registered when what it guards is built, with the export service.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "timesheets"

VIEW: Final = "timesheets.view"
ACTIVITIES_MANAGE: Final = "timesheets.activities.manage"
REOPEN: Final = "timesheets.reopen"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(ACTIVITIES_MANAGE),
    PermissionDefinition(REOPEN),
)

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.timesheets", default=False)
