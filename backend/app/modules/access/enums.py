"""Allowlisted values of roles and role assignments (DATABASE_SCHEMA §5)."""

from enum import StrEnum
from typing import Final


class AssignmentScope(StrEnum):
    """Where a role assignment applies. It narrows the data scopes its role grants (PERMISSIONS §3).

    `project` scopes need the `projects` module (Phase 5); until then they can't be assigned.
    """

    ORGANIZATION = "organization"
    BRANCH = "branch"
    DEPARTMENT = "department"
    PROJECT = "project"


# The system role: every permission at `all` scope, never editable (PERMISSIONS §5).
SUPER_ADMIN: Final = "super_admin"
# Held implicitly by every internal user who is employed in the organization (PERMISSIONS §1).
EMPLOYEE: Final = "employee"
# Templates whose holders administer the platform: only a super admin assigns them (SoD-06).
ADMIN_TEMPLATES: Final = frozenset({SUPER_ADMIN, "it_admin", "auditor"})
