"""Permissions of the `projects` module (PERMISSIONS §4.3, D-135).

Their descriptions are `permissions.projects.*` in the module's catalogs. A `project` scope reaches
the projects somebody manages or is a member of (`services/reach.py`).
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "projects"

VIEW: Final = "projects.view"
# Starting one from a signed contract.
CREATE: Final = "projects.create"
# Its details, manager, progress, and documents, and what becomes of it.
UPDATE: Final = "projects.update"
# One still in planning, such as one made by mistake.
DELETE: Final = "projects.delete"
MEMBERS_MANAGE: Final = "projects.members.manage"
# The plan: the work breakdown structure, tasks, and milestones (D-136). Whoever a task is given to
# moves it on without this.
TASKS_MANAGE: Final = "projects.tasks.manage"
# Its budget, against what was committed and spent (D-137).
BUDGETS_VIEW: Final = "projects.budgets.view"
# Preparing one and sending it for approval. Approving is the workflow's: no permission grants it.
BUDGETS_MANAGE: Final = "projects.budgets.manage"
# What its contract is worth.
COSTS_VIEW: Final = "projects.costs.view"
# The organization's list of project types.
CATEGORIES_MANAGE: Final = "projects.categories.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(MEMBERS_MANAGE),
    PermissionDefinition(TASKS_MANAGE),
    PermissionDefinition(BUDGETS_VIEW, sensitive=True),
    PermissionDefinition(BUDGETS_MANAGE),
    PermissionDefinition(COSTS_VIEW, sensitive=True),
    PermissionDefinition(CATEGORIES_MANAGE),
)

# Off until Phase 5 is signed off.
MODULE_FLAG: Final = FeatureFlagDefinition("module.projects", default=False)
