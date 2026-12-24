"""Reads what is on hand, the ledger, lots, and serial numbers (D-162): those of the warehouses
that the caller's grant reaches."""

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.inventory.enums import SerialStatus
from app.modules.inventory.models import (
    Lot,
    Product,
    ProductCost,
    SerialNumber,
    StockMove,
    StockOperation,
    StockQuant,
    StorageLocation,
)
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.repositories.stock import Held, StockRepository
from app.modules.inventory.schemas.moves import (
    STOCK_COST_FIELDS,
    ProductStockRead,
    SerialNumberRead,
    SerialSummary,
    StockMoveListItem,
    StockOnHand,
    WarehouseStock,
)
from app.modules.inventory.services.access import sees_average_costs
from app.modules.inventory.services.move_views import move_items
from app.modules.inventory.services.places import StockNames
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import money
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.masking import without
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found


class StockReader:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.reach = StockReach(access.scope)
        self.names = StockNames(session, access.organization_id)

    async def on_hand(self, query: ListQuery) -> ListResponse[StockOnHand]:
        """Only bins with something in them."""
        # Joined for the filters and the order: a bin's warehouse, and a product's number.
        statement = (
            self._records(StockQuant)
            .scoped(StockQuant.quantity != 0, self.reach.in_location(StockQuant.location_id))
            .join(StorageLocation, StorageLocation.id == StockQuant.location_id)
            .join(Product, Product.id == StockQuant.product_id)
        )
        page: Page[StockQuant] = await paginate(self.session, statement, query)
        await self.names.load(page.items)
        places = await self.names.places({each.location_id for each in page.items})
        items = [
            StockOnHand(
                id=each.id,
                **self.names.of(each),
                quantity=each.quantity,
                reserved_quantity=each.reserved_quantity,
                location=places[each.location_id],
                updated_at=each.updated_at,
            )
            for each in page.items
        ]
        return listed(page, items)

    async def of_product(self, product_id: uuid.UUID) -> ProductStockRead:
        product = found(await self._records(Product).get(product_id))
        stock = StockRepository(self.session, self.organization_id)
        reached = self.reach.in_location(StockQuant.location_id)
        held = await stock.by_warehouse(product_id, reached)
        warehouses = await self.names.warehouses({each.warehouse_id for each in held})
        cost = await self._records(ProductCost).one(ProductCost.product_id == product_id)
        rows = [
            WarehouseStock(warehouse=warehouses[each.warehouse_id], **_totals([each]))
            for each in held
        ]
        read = ProductStockRead(
            unit=(await self.names.products({product.id}))[product.id].unit,
            warehouses=sorted(rows, key=lambda row: row.warehouse.code),
            average_cost=money(cost.average_cost, cost.currency_code) if cost else None,
            **_totals(held),
        )
        return read if await sees_average_costs(self.access) else without(read, STOCK_COST_FIELDS)

    async def moves(self, query: ListQuery) -> ListResponse[StockMoveListItem]:
        statement = (
            self._records(StockMove)
            .scoped(self.reach.moves())
            .join(StockOperation, StockOperation.id == StockMove.operation_id)
        )
        page: Page[StockMove] = await paginate(self.session, statement, query)
        return listed(page, await move_items(self.names, page.items))

    async def lots(self, query: ListQuery) -> Page[Lot]:
        reached = self.reach.moved(StockMove.lot_id, Lot.id)
        return await paginate(self.session, self._records(Lot).scoped(reached), query)

    async def serials(self, query: ListQuery) -> ListResponse[SerialNumberRead]:
        statement = self._records(SerialNumber).scoped(self._serial_reached())
        page: Page[SerialNumber] = await paginate(self.session, statement, query)
        return listed(page, await self._serial_items(page.items))

    async def serial(self, serial_id: uuid.UUID) -> SerialNumberRead:
        serials = self._records(SerialNumber)
        serial = found(await serials.one(SerialNumber.id == serial_id, self._serial_reached()))
        [item] = await self._serial_items([serial])
        return item

    def _serial_reached(self) -> Any:
        return self.reach.moved(StockMove.serial_id, SerialNumber.id)

    async def _serial_items(self, serials: Sequence[SerialNumber]) -> list[SerialNumberRead]:
        """Where one is shows only in a warehouse that is reached: it may have gone elsewhere."""
        held = await self._records(StockQuant).all(
            StockQuant.serial_id.in_({each.id for each in serials}),
            StockQuant.quantity > 0,
            self.reach.in_location(StockQuant.location_id),
        )
        places = await self.names.places({each.location_id for each in held})
        where = {each.serial_id: places[each.location_id] for each in held}
        products = await self.names.products({each.product_id for each in serials})
        return [
            SerialNumberRead(
                **SerialSummary.model_validate(each).model_dump(),
                product=products[each.product_id],
                status=SerialStatus(each.status),
                location=where.get(each.id),
                created_at=each.created_at,
            )
            for each in serials
        ]

    def _records(self, model: Any) -> RecordRepository[Any]:
        return RecordRepository(self.session, model, self.organization_id)


def _totals(held: Sequence[Held]) -> dict[str, Decimal]:
    quantity = sum((each.quantity for each in held), Decimal(0))
    reserved = sum((each.reserved for each in held), Decimal(0))
    damaged = sum((each.damaged for each in held), Decimal(0))
    return {
        "quantity": quantity,
        "reserved_quantity": reserved,
        "damaged_quantity": damaged,
        "available_quantity": quantity - reserved - damaged,
    }
