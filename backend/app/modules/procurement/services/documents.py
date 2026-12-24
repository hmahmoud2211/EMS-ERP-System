"""Suppliers keep documents of the library, such as certificates and agreements, and so do purchase
requests, such as a specification (D-125, D-166, D-167). Whoever sees the record sees them, as the
documents module decides, and whoever may change it links them."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.procurement.models import PURCHASE_REQUEST, SUPPLIER, Supplier
from app.modules.procurement.permissions import SUPPLIERS_MANAGE, VIEW
from app.modules.procurement.repositories.suppliers import SupplierRepository
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.request_desk import RequestDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.linked_records import LinkTarget


async def _reads(session: AsyncSession, caller: Caller, supplier_id: uuid.UUID) -> bool:
    if await caller.grant_for(VIEW) is None:
        return False
    suppliers = SupplierRepository(session, caller.organization_id)
    return await suppliers.any(Supplier.id == supplier_id)


async def _changes(session: AsyncSession, caller: Caller, supplier_id: uuid.UUID) -> bool:
    suppliers = SupplierRepository(session, caller.organization_id)
    if await suppliers.get(supplier_id, lock=True) is None:
        return False
    return await may(caller, SUPPLIERS_MANAGE)


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    async def reads(session: AsyncSession, caller: Caller, request_id: uuid.UUID) -> bool:
        return await RequestDesk(session, registry, caller).seen(request_id) is not None

    async def changes(session: AsyncSession, caller: Caller, request_id: uuid.UUID) -> bool:
        desk = RequestDesk(session, registry, caller)
        if await desk.requests.get(request_id, lock=True) is None:
            return False
        return await desk.may_manage(request_id)

    return (
        LinkTarget(SUPPLIER, _reads, _changes),
        LinkTarget(PURCHASE_REQUEST, reads, changes),
    )
