"""Public interface of `inventory`, the only part other modules may import (ARCHITECTURE §6.2).

Purchasing names the products of the catalogue (D-166, D-167):

- `check_product`: one in use, which stays so until the caller's transaction ends, or `422` for the
  field that names it. A quotation's line names one too (D-174);
- `check_items`: the same for the lines of a request, and the units of what isn't in the
  catalogue;
- `named_products`: how products show on others' records, with the unit they are counted in, and
  `named_units`, the units alone;
- `product_summaries`: only their number, kind, and names;
- `PurchasedStock`: stock that comes in with a goods receipt, and goes back to its supplier, in
  the caller's transaction (D-170);
- `StockCosts`: costs that become known after goods came in, such as customs, which make what is
  in stock worth more (D-171);
- `check_warehouse`: one in use that a scope reaches, or `422`; `in_warehouses`: the condition that
  a record's warehouse is reached; `named_warehouses`, and `named_places` for bins:
  how they show.
"""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.enums import Tracking
from app.modules.inventory.models import Product, UnitOfMeasure, Warehouse
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.catalogs import UnitSummary
from app.modules.inventory.schemas.moves import StockPlace
from app.modules.inventory.schemas.products import NamedProduct, ProductSummary
from app.modules.inventory.schemas.warehouses import WarehouseSummary
from app.modules.inventory.services.items import WantedItem, check_items
from app.modules.inventory.services.places import StockNames
from app.modules.inventory.services.purchases import BoughtGoods, Goods, PurchasedStock
from app.modules.inventory.services.revaluing import AddedCost, StockCosts
from app.modules.inventory.services.sources import Source
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck
from app.shared.services.scope import OrgScope

__all__ = [
    "AddedCost",
    "BoughtGoods",
    "Goods",
    "NamedProduct",
    "ProductSummary",
    "PurchasedStock",
    "Source",
    "StockCosts",
    "StockPlace",
    "UnitSummary",
    "WantedItem",
    "WarehouseSummary",
    "check_items",
    "check_product",
    "check_warehouse",
    "in_warehouses",
    "named_places",
    "named_products",
    "named_units",
    "named_warehouses",
    "product_summaries",
]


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
            tracking=Tracking(product.tracking),
        )
        for product in products.values()
    }


async def product_summaries(
    session: AsyncSession, organization_id: uuid.UUID, product_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ProductSummary]:
    """By id, those out of use too."""
    products = await RecordRepository(session, Product, organization_id).among(product_ids)
    return {each.id: ProductSummary.model_validate(each) for each in products.values()}


async def named_units(
    session: AsyncSession, organization_id: uuid.UUID, unit_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, UnitSummary]:
    units = await RecordRepository(session, UnitOfMeasure, organization_id).among(unit_ids)
    return {unit.id: UnitSummary.model_validate(unit) for unit in units.values()}


async def check_warehouse(
    session: AsyncSession, scope: OrgScope, field: str, warehouse_id: uuid.UUID
) -> None:
    references = ReferenceCheck()
    warehouses = RecordRepository(session, Warehouse, scope.organization_id)
    reached = StockReach(scope).warehouses()
    references.check(field, await warehouses.one(Warehouse.id == warehouse_id, reached))
    references.raise_if_any()


def in_warehouses(scope: OrgScope, column: Any) -> ColumnElement[bool]:
    return StockReach(scope).in_warehouse(column)


async def named_warehouses(
    session: AsyncSession, organization_id: uuid.UUID, warehouse_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, WarehouseSummary]:
    records = RecordRepository(session, Warehouse, organization_id)
    warehouses = await records.among(warehouse_ids)
    return {each.id: WarehouseSummary.model_validate(each) for each in warehouses.values()}


async def named_places(
    session: AsyncSession, organization_id: uuid.UUID, location_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockPlace]:
    return await StockNames(session, organization_id).places({*location_ids})
