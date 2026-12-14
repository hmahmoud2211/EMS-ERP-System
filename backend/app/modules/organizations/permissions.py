"""Permissions of the `organizations` module (PERMISSIONS §4.1).

`organizations.cost_centers.manage` (Phase 2) and `organizations.locations.manage` (Phase 3) are
registered when their records are built.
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

PERMISSIONS: Final = (
    PermissionDefinition(
        VIEW, "View the organization structure: companies, branches, departments, teams, positions"
    ),
    PermissionDefinition(CREATE, "Create companies and legal entities (group-wide scope only)"),
    PermissionDefinition(UPDATE, "Update companies and legal entities"),
    PermissionDefinition(BRANCHES_MANAGE, "Create, update, deactivate, and delete branches"),
    PermissionDefinition(DEPARTMENTS_MANAGE, "Create, update, move, and deactivate departments"),
    PermissionDefinition(TEAMS_MANAGE, "Create, update, deactivate, and delete teams"),
    PermissionDefinition(POSITIONS_MANAGE, "Create, update, deactivate, and delete job positions"),
)
