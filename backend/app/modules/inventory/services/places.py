"""Names what stock records refer to, with a fixed number of queries for a page (D-162)."""

import uuid
from collections.abc import Iterable, Mapping
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.enums import Tracking
from app.modules.inventory.models import (
    Lot,
    Product,
    SerialNumber,
    StorageLocation,
    UnitOfMeasure,
    Warehouse,
)
from app.modules.inventory.schemas.catalogs import UnitSummary
from app.modules.inventory.schemas.counts import CountedProduct
from app.modules.inventory.schemas.moves import (
    LotSummary,
    SerialSummary,
    StockedProduct,
    StockPlace,
)
from app.modules.inventory.schemas.products import ProductSummary
from app.modules.inventory.schemas.warehouses import StorageLocationSummary, WarehouseSummary
from app.shared.repositories.records import RecordRepository


class Stocked(Protocol):
    """A move, or what is in a bin."""

    product_id: Any
    lot_id: Any
    serial_id: Any


class StockNames:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self._lots: Mapping[uuid.UUID, Lot] = {}
        self._serials: Mapping[uuid.UUID, SerialNumber] = {}
        self._products: Mapping[uuid.UUID, StockedProduct] = {}

    async def load(self, records: Iterable[Stocked]) -> None:
        known = list(records)
        self._products = await self.products({each.product_id for each in known})
        self._lots = await self._named(Lot, {each.lot_id for each in known})
        self._serials = await self._named(SerialNumber, {each.serial_id for each in known})

    def of(self, record: Stocked) -> dict[str, Any]:
        """The product, the lot, and the serial number of one that was loaded."""
        lot, serial = self._lots.get(record.lot_id), self._serials.get(record.serial_id)
        return {
            "product": self._products[record.product_id],
            "lot": LotSummary.model_validate(lot) if lot else None,
            "serial": SerialSummary.model_validate(serial) if serial else None,
        }

    async def products(self, ids: set[uuid.UUID]) -> dict[uuid.UUID, StockedProduct]:
        products: dict[uuid.UUID, Product] = await self._named(Product, ids)
        units = await self._named(UnitOfMeasure, {each.unit_id for each in products.values()})
        return {
            each.id: StockedProduct(
                **ProductSummary.model_validate(each).model_dump(),
                unit=UnitSummary.model_validate(units[each.unit_id]),
            )
            for each in products.values()
        }

    async def counted(self, ids: set[uuid.UUID]) -> dict[uuid.UUID, CountedProduct]:
        products: dict[uuid.UUID, Product] = await self._named(Product, ids)
        return {
            product_id: CountedProduct(
                **dict(summary),
                barcode=products[product_id].barcode,
                tracking=Tracking(products[product_id].tracking),
            )
            for product_id, summary in (await self.products(ids)).items()
        }

    async def places(self, location_ids: set[uuid.UUID | None]) -> dict[Any, StockPlace]:
        locations = await self._named(StorageLocation, location_ids)
        warehouses = await self.warehouses({each.warehouse_id for each in locations.values()})
        return {
            each.id: StockPlace(
                **StorageLocationSummary.model_validate(each).model_dump(),
                warehouse=warehouses[each.warehouse_id],
            )
            for each in locations.values()
        }

    async def lots(self, ids: set[uuid.UUID | None]) -> dict[uuid.UUID, Lot]:
        return await self._named(Lot, ids)

    async def warehouses(self, ids: set[uuid.UUID | None]) -> dict[Any, WarehouseSummary]:
        warehouses = await self._named(Warehouse, ids)
        return {each.id: WarehouseSummary.model_validate(each) for each in warehouses.values()}

    async def _named(self, model: Any, ids: Iterable[uuid.UUID | None]) -> dict[uuid.UUID, Any]:
        records: RecordRepository[Any] = RecordRepository(self.session, model, self.organization_id)
        return await records.among({each for each in ids if each is not None})
