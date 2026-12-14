"""Permissions of the `users` module (PERMISSIONS §4.1).

Their descriptions are `permissions.users.*` in the module's catalogs.

`users.export` comes with the shared export service. `users.reset_mfa` needs step-up (§9).
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "users"

VIEW: Final = "users.view"
CREATE: Final = "users.create"
UPDATE: Final = "users.update"
SUSPEND: Final = "users.suspend"
UNLOCK: Final = "users.unlock"
REVOKE_SESSIONS: Final = "users.sessions.revoke"
RESET_MFA: Final = "users.reset_mfa"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(SUSPEND),
    PermissionDefinition(UNLOCK),
    PermissionDefinition(REVOKE_SESSIONS),
    PermissionDefinition(RESET_MFA, sensitive=True),
)
