"""Permissions of the `access` module (PERMISSIONS §4.1).

Their descriptions are `permissions.access.*` in the module's catalogs. `access.assignments.manage`
is sensitive and needs step-up (§9); nobody can grant roles to themselves (SoD-06). The permission
catalogue and the roles describe access, not anyone's records, so viewing them has no data scope.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "access"

PERMISSIONS_VIEW: Final = "access.permissions.view"
ROLES_VIEW: Final = "access.roles.view"
ROLES_CREATE: Final = "access.roles.create"
ROLES_UPDATE: Final = "access.roles.update"
ROLES_DELETE: Final = "access.roles.delete"
ASSIGNMENTS_VIEW: Final = "access.assignments.view"
ASSIGNMENTS_MANAGE: Final = "access.assignments.manage"

PERMISSIONS: Final = (
    PermissionDefinition(PERMISSIONS_VIEW, scoped=False),
    PermissionDefinition(ROLES_VIEW, scoped=False),
    PermissionDefinition(ROLES_CREATE),
    PermissionDefinition(ROLES_UPDATE),
    PermissionDefinition(ROLES_DELETE),
    PermissionDefinition(ASSIGNMENTS_VIEW),
    PermissionDefinition(ASSIGNMENTS_MANAGE, sensitive=True),
)
