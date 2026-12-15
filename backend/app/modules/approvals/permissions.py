"""Permissions of the `approvals` module (PERMISSIONS §4.2).

Their descriptions are `permissions.approvals.*` in the module's catalogs. Acting on a task needs
`approvals.tasks.act`, which every employee holds through the `employee` template; which tasks a
user may act on is decided by the routing, not by a scope (D-089). Request types, forms, and
generic requests add theirs with P2-04.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "approvals"

TASKS_ACT: Final = "approvals.tasks.act"
REQUESTS_VIEW: Final = "approvals.requests.view"
WORKFLOWS_VIEW: Final = "approvals.workflows.view"
WORKFLOWS_MANAGE: Final = "approvals.workflows.manage"
DELEGATIONS_MANAGE: Final = "approvals.delegations.manage"

PERMISSIONS: Final = (
    PermissionDefinition(TASKS_ACT, scoped=False),
    PermissionDefinition(REQUESTS_VIEW),
    PermissionDefinition(WORKFLOWS_VIEW, scoped=False),
    PermissionDefinition(WORKFLOWS_MANAGE, scoped=False),
    PermissionDefinition(DELEGATIONS_MANAGE, scoped=False),
)
