"""Schemas for the ledger of stock, and for what is on hand (D-162)."""

import uuid
from datetime import date, datetime
from typing import Final

from pydantic import Field

from app.modules.inventory.enums import MoveKind, SerialStatus
from app.modules.inventory.schemas.catalogs import UnitSummary
from app.modules.inventory.schemas.products import ProductSummary
from app.modules.inventory.schemas.warehouses import StorageLocationSummary, WarehouseSummary
from app.shared.schemas.base import ResponseSchema
from app.shared.schemas.money import Money, PlainDecimal

# Left out without `inventory.valuation.view`.
MOVE_COST_FIELDS: Final = frozenset({"unit_cost", "value", "cost_variance"})
STOCK_COST_FIELDS: Final = frozenset({"average_cost"})


class StockedProduct(ProductSummary):
    unit: UnitSummary


class LotSummary(ResponseSchema):
    id: uuid.UUID
    number: str
    expires_on: date | None


class SerialSummary(ResponseSchema):
    id: uuid.UUID
    number: str


class StockPlace(StorageLocationSummary):
    """A bin, with its warehouse."""

    warehouse: WarehouseSummary


class _Stocked(ResponseSchema):
    id: uuid.UUID
    product: StockedProduct
    lot: LotSummary | None
    serial: SerialSummary | None
    quantity: PlainDecimal


class StockMoveListItem(_Stocked):
    operation_id: uuid.UUID
    operation_number: str
    kind: MoveKind
    from_location: StockPlace | None
    to_location: StockPlace | None
    returned_move_id: uuid.UUID | None = Field(description="Of a return: the issue's move")
    reservation_id: uuid.UUID | None = Field(description="Of an issue: what it was kept for")
    created_at: datetime


class StockMoveRead(StockMoveListItem):
    returned_quantity: PlainDecimal = Field(description="Of an issue: how much came back since")
    unit_cost: Money
    value: Money
    cost_variance: Money = Field(
        description="Of what came in: how much more it cost than what went out below zero before "
        "it came, which it covers"
    )


class StockOnHand(_Stocked):
    """What is in one bin, of one lot or serial number where the product has them."""

    location: StockPlace
    reserved_quantity: PlainDecimal
    updated_at: datetime


class _Totals(ResponseSchema):
    quantity: PlainDecimal
    reserved_quantity: PlainDecimal
    damaged_quantity: PlainDecimal
    available_quantity: PlainDecimal = Field(description="Neither reserved nor damaged")


class WarehouseStock(_Totals):
    warehouse: WarehouseSummary


class ProductStockRead(_Totals):
    """In the warehouses that the caller's grant reaches."""

    unit: UnitSummary
    warehouses: list[WarehouseStock]
    average_cost: Money | None = Field(
        description="In the whole organization. Null until something came in"
    )


class SerialNumberRead(SerialSummary):
    """Its history is `/stock-moves?serial_id=`."""

    product: StockedProduct
    status: SerialStatus
    location: StockPlace | None = Field(description="Where it is while it is in stock")
    created_at: datetime
