"""Builds the read models of products, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.inventory.enums import Tracking
from app.modules.inventory.models import Manufacturer, Product, ProductCategory, UnitOfMeasure
from app.modules.inventory.schemas.catalogs import (
    ManufacturerSummary,
    ProductCategorySummary,
    UnitSummary,
)
from app.modules.inventory.schemas.products import (
    ProductListItem,
    ProductRead,
    ProductSummary,
    SpecificationRead,
)
from app.modules.inventory.services.access import may_manage
from app.modules.inventory.services.specifications import specifications_of
from app.modules.organizations.interface import RecordStatus
from app.shared.repositories.records import RecordRepository


class ProductViews:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id

    async def list_items(self, products: Collection[Product]) -> list[ProductListItem]:
        categories = await self._named(ProductCategory, {each.category_id for each in products})
        units = await self._named(UnitOfMeasure, {each.unit_id for each in products})
        makers = await self._named(
            Manufacturer, {each.manufacturer_id for each in products if each.manufacturer_id}
        )
        return [
            ProductListItem(
                **ProductSummary.model_validate(product).model_dump(),
                category=ProductCategorySummary.model_validate(categories[product.category_id]),
                unit=UnitSummary.model_validate(units[product.unit_id]),
                manufacturer=ManufacturerSummary.model_validate(makers[product.manufacturer_id])
                if product.manufacturer_id
                else None,
                brand=product.brand,
                model_number=product.model_number,
                part_number=product.part_number,
                barcode=product.barcode,
                tracking=Tracking(product.tracking),
                status=RecordStatus(product.status),
                version=product.version,
                created_at=product.created_at,
                updated_at=product.updated_at,
            )
            for product in products
        ]

    async def read(self, product: Product) -> ProductRead:
        [item] = await self.list_items([product])
        known = await specifications_of(self.session, self.organization_id, product.id)
        return ProductRead(
            **item.model_dump(),
            description=product.description,
            specifications=[SpecificationRead.model_validate(each) for each in known],
            can_manage=await may_manage(self.access),
        )

    async def _named(self, model: type[Any], ids: set[uuid.UUID]) -> dict[uuid.UUID, Any]:
        records: RecordRepository[Any] = RecordRepository(self.session, model, self.organization_id)
        return await records.among(ids)
