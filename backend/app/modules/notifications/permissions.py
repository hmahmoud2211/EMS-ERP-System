"""The module's permissions (PERMISSIONS §4.2).

A user's own notifications, preferences, and devices need no permission: any member of the active
organization reaches them while the module is on there (D-091). Configuring which types an
organization sends, and on which channels, needs `notifications.types.manage`.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "notifications"

TYPES_MANAGE: Final = "notifications.types.manage"

PERMISSIONS: Final = (PermissionDefinition(TYPES_MANAGE, scoped=False),)
