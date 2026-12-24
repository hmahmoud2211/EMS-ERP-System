"""Who may do what with the catalogue, which is the whole organization's (D-161), and who sees what
stock cost (D-162)."""

import uuid
from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.inventory.models import Warehouse
from app.modules.inventory.permissions import PRODUCTS_MANAGE, VALUATION_VIEW
from app.modules.inventory.repositories.reach import StockReach
from app.shared.services.scope import OrgScope


async def may_manage(caller: Caller) -> bool:
    """A narrower grant reads the catalogue and doesn't change it."""
    grant = await caller.grant_for(PRODUCTS_MANAGE)
    return grant is not None and OrgScope(caller.organization_id, grant.scope).is_organization_wide


async def costs_seen_in(
    session: AsyncSession, caller: Caller, warehouse_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Those of the warehouses whose costs `inventory.valuation.view` shows the caller."""
    grant = await caller.grant_for(VALUATION_VIEW)
    if grant is None:
        return set()
    scope = OrgScope(caller.organization_id, grant.scope, grant.reach)
    statement = select(Warehouse.id).where(
        scope.where(Warehouse.organization_id),
        Warehouse.id.in_(warehouse_ids),
        StockReach(scope).warehouses(),
    )
    return set((await session.execute(statement)).scalars())


async def sees_costs(session: AsyncSession, caller: Caller, warehouse_id: uuid.UUID) -> bool:
    return warehouse_id in await costs_seen_in(session, caller, {warehouse_id})


async def sees_average_costs(caller: Caller) -> bool:
    """A product costs the same in every warehouse, so a branch's grant is enough."""
    return await caller.grant_for(VALUATION_VIEW) is not None
