"""Permissions of the `attendance` module (PERMISSIONS §4.3, D-103).

Their descriptions are `permissions.attendance.*` in the module's catalogs. `attendance.view` shows
the employees its scope reaches. One's own days need no permission (PERMISSIONS §6.2).

`attendance.records.manage`, `attendance.policies.manage`, and `attendance.export` are registered
when what they guard is built (P3-05).
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "attendance"

VIEW: Final = "attendance.view"
SCHEDULES_MANAGE: Final = "attendance.schedules.manage"

PERMISSIONS: Final = (PermissionDefinition(VIEW), PermissionDefinition(SCHEDULES_MANAGE))

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.attendance", default=False)
