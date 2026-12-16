"""Permissions of the `organizations` module (PERMISSIONS §4.1).

Their descriptions are `permissions.organizations.*` in the module's catalogs.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "organizations"

VIEW: Final = "organizations.view"
CREATE: Final = "organizations.create"
UPDATE: Final = "organizations.update"
BRANCHES_MANAGE: Final = "organizations.branches.manage"
DEPARTMENTS_MANAGE: Final = "organizations.departments.manage"
TEAMS_MANAGE: Final = "organizations.teams.manage"
POSITIONS_MANAGE: Final = "organizations.positions.manage"
COST_CENTERS_MANAGE: Final = "organizations.cost_centers.manage"
LOCATIONS_MANAGE: Final = "organizations.locations.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(BRANCHES_MANAGE),
    PermissionDefinition(DEPARTMENTS_MANAGE),
    PermissionDefinition(TEAMS_MANAGE),
    PermissionDefinition(POSITIONS_MANAGE),
    PermissionDefinition(COST_CENTERS_MANAGE),
    PermissionDefinition(LOCATIONS_MANAGE),
)
