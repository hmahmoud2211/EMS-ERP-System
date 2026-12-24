"""Products keep documents of the library, such as datasheets and manuals (D-125, D-161). Whoever
sees the catalogue sees them, as the documents module decides, and whoever may change it links
them."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.inventory.models import PRODUCT, Product
from app.modules.inventory.permissions import VIEW
from app.modules.inventory.services.access import may_manage
from app.shared.repositories.records import RecordRepository
from app.shared.services.linked_records import LinkTarget


async def _reads(session: AsyncSession, caller: Caller, product_id: uuid.UUID) -> bool:
    if await caller.grant_for(VIEW) is None:
        return False
    products = RecordRepository(session, Product, caller.organization_id)
    return await products.any(Product.id == product_id)


async def _changes(session: AsyncSession, caller: Caller, product_id: uuid.UUID) -> bool:
    products = RecordRepository(session, Product, caller.organization_id)
    if await products.get(product_id, lock=True) is None:
        return False
    return await may_manage(caller)


LINK_TARGET: Final = LinkTarget(PRODUCT, _reads, _changes)
