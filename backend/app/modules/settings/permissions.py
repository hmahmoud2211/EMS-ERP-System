"""Permissions of the `settings` module (PERMISSIONS §4.1).

Their descriptions are `permissions.settings.*` in the module's catalogs. Currencies are every
organization's, so managing them needs a group-wide grant (D-095).
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "settings"

VIEW: Final = "settings.view"
MODULES_MANAGE: Final = "settings.modules.manage"
FEATURE_FLAGS_MANAGE: Final = "settings.feature_flags.manage"
PASSWORD_POLICY_MANAGE: Final = "settings.password_policy.manage"  # noqa: S105  # A code.
BRANDING_MANAGE: Final = "settings.branding.manage"
SEQUENCES_MANAGE: Final = "settings.sequences.manage"
CURRENCIES_MANAGE: Final = "settings.currencies.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(MODULES_MANAGE),
    PermissionDefinition(FEATURE_FLAGS_MANAGE),
    PermissionDefinition(PASSWORD_POLICY_MANAGE, sensitive=True),
    PermissionDefinition(BRANDING_MANAGE),
    PermissionDefinition(SEQUENCES_MANAGE),
    PermissionDefinition(CURRENCIES_MANAGE),
)
