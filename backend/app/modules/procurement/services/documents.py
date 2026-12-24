"""Suppliers keep documents of the library, such as certificates and agreements (D-125, D-166).
Whoever sees suppliers sees them, as the documents module decides, and whoever may change suppliers
links them."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.procurement.models import SUPPLIER, Supplier
from app.modules.procurement.permissions import SUPPLIERS_MANAGE, VIEW
from app.modules.procurement.repositories.suppliers import SupplierRepository
from app.modules.procurement.services.desk import may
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


LINK_TARGET: Final = LinkTarget(SUPPLIER, _reads, _changes)
