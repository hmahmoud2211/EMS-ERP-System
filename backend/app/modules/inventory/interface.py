"""Public interface of `inventory`, the only part other modules may import (ARCHITECTURE §6.2).

Purchasing names the products of the catalogue (D-166):

- `check_product`: one in use, which stays so until the caller's transaction ends, or `422` for the
  field that names it;
- `named_products`: how products show on others' records, with the unit they are counted in.
"""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import Product, UnitOfMeasure
from app.modules.inventory.schemas.catalogs import UnitSummary
from app.modules.inventory.schemas.products import NamedProduct, ProductSummary
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck

__all__ = ["NamedProduct", "check_product", "named_products"]


async def check_product(
    session: AsyncSession, organization_id: uuid.UUID, field: str, product_id: uuid.UUID
) -> None:
    products = await RecordRepository(session, Product, organization_id).among(
        {product_id}, share=True
    )
    references = ReferenceCheck()
    references.check(field, products.get(product_id))
    references.raise_if_any()


async def named_products(
    session: AsyncSession, organization_id: uuid.UUID, product_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, NamedProduct]:
    """By id, those out of use too."""
    products = await RecordRepository(session, Product, organization_id).among(product_ids)
    units = await RecordRepository(session, UnitOfMeasure, organization_id).among(
        {product.unit_id for product in products.values()}
    )
    return {
        product.id: NamedProduct(
            **ProductSummary.model_validate(product).model_dump(),
            unit=UnitSummary.model_validate(units[product.unit_id]),
        )
        for product in products.values()
    }
