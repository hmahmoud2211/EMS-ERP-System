"""Who may do what with the catalogue (D-161). It is the whole organization's."""

from app.core.permissions import Caller
from app.modules.inventory.permissions import PRODUCTS_MANAGE
from app.shared.services.scope import OrgScope


async def may_manage(caller: Caller) -> bool:
    """A narrower grant reads the catalogue and doesn't change it."""
    grant = await caller.grant_for(PRODUCTS_MANAGE)
    return grant is not None and OrgScope(caller.organization_id, grant.scope).is_organization_wide
