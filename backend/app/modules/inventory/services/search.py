"""Products in global search (D-094), for whoever sees the catalogue."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.inventory.models import PRODUCT, Product
from app.modules.inventory.permissions import VIEW
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, _: ModuleRegistry, caller: Caller
) -> Select[Product] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    return RecordRepository(session, Product, caller.organization_id).scoped()


async def _describe(_: AsyncSession, products: Sequence[Product]) -> list[Found]:
    return [
        Found(product.name_en, product.name_ar, product.number, product.number)
        for product in products
    ]


SOURCE: Final[SearchSource[Any]] = SearchSource(
    PRODUCT, "/inventory/products/{id}", Product.id, Product.search_text, _visible, _describe
)
