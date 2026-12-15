"""Whose requests an overseer sees (PERMISSIONS §4.2): those of the people in the reach of their
`approvals.requests.view`."""

from sqlalchemy import ColumnElement, or_

from app.modules.approvals.models import WorkflowInstance
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import OrgScope


def overseen(scope: OrgScope, registry: ModuleRegistry) -> ColumnElement[bool] | None:
    """The instances a grant of `approvals.requests.view` covers; None for every one."""
    reach = scope.narrow_reach
    if reach is None:
        return None
    requester = WorkflowInstance.requester_user_id
    within = [reach.among_users(requester)]
    placements = registry.placement_provider
    if placements is not None:
        within.append(requester.in_(placements.user_ids(scope.organization_id, reach)))
    return or_(*within)
