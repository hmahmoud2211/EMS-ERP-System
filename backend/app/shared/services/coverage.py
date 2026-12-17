"""Which accounts a caller's grant covers (PERMISSIONS §3, D-072).

For records that belong to somebody, such as a document's owner or a customer's account manager: a
narrow grant reaches the records of the people in it.
"""

from typing import TYPE_CHECKING, Any

from sqlalchemy import ColumnElement, false, or_, true

from app.shared.services.scope import OrgScope

if TYPE_CHECKING:
    from app.core.permissions import Caller
    from app.shared.registries import ModuleRegistry


async def covers(
    registry: ModuleRegistry, caller: Caller, permission: str, user_column: Any
) -> ColumnElement[bool]:
    """The condition that `user_column` names an account in the reach of the caller's grant of
    `permission`. False without one, and true for the whole organization."""
    grant = await caller.grant_for(permission)
    if grant is None:
        return false()
    reach = OrgScope(caller.organization_id, grant.scope, grant.reach).narrow_reach
    if reach is None:
        return true()
    within = [reach.among_users(user_column)]
    if registry.placement_provider is not None:
        people = registry.placement_provider.user_ids(caller.organization_id, reach)
        within.append(user_column.in_(people))
    return or_(*within)
