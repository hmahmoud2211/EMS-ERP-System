"""Permissions of the `attendance` module (PERMISSIONS §4.3, D-103, D-104).

Their descriptions are `permissions.attendance.*` in the module's catalogs. `attendance.view` shows
the employees its scope reaches. One's own days need no permission (PERMISSIONS §6.2).

`attendance.export` is registered when what it guards is built, with the export service.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "attendance"

VIEW: Final = "attendance.view"
SCHEDULES_MANAGE: Final = "attendance.schedules.manage"
RECORDS_MANAGE: Final = "attendance.records.manage"
POLICIES_MANAGE: Final = "attendance.policies.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(SCHEDULES_MANAGE),
    PermissionDefinition(RECORDS_MANAGE),
    PermissionDefinition(POLICIES_MANAGE),
)

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.attendance", default=False)
# Off until the organization turns it on, and tells its people (D-104).
LOCATION_FLAG: Final = FeatureFlagDefinition("attendance.location_check", default=False)
