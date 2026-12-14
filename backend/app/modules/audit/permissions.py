"""Permissions of the `audit` module (PERMISSIONS §4.1).

Their descriptions are `permissions.audit.*` in the module's catalogs. `audit.view` is sensitive:
the trail shows every change, with the values that changed. `audit.export` comes with the export
service.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "audit"

VIEW: Final = "audit.view"
SECURITY_EVENTS_VIEW: Final = "audit.security_events.view"
LOGIN_HISTORY_VIEW: Final = "audit.login_history.view"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW, sensitive=True),
    PermissionDefinition(SECURITY_EVENTS_VIEW),
    PermissionDefinition(LOGIN_HISTORY_VIEW),
)
