"""Permissions of the `users` module (PERMISSIONS §4.1).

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
    PermissionDefinition(VIEW, "View user accounts"),
    PermissionDefinition(CREATE, "Create user accounts with an initial password"),
    PermissionDefinition(UPDATE, "Update user accounts: email, name, phone, language, time zone"),
    PermissionDefinition(SUSPEND, "Suspend and reactivate user accounts; suspending ends sessions"),
    PermissionDefinition(UNLOCK, "Clear a temporary sign-in lock"),
    PermissionDefinition(REVOKE_SESSIONS, "End another user's sessions"),
    PermissionDefinition(RESET_MFA, "Turn off another user's MFA, for example after a lost phone"),
)
