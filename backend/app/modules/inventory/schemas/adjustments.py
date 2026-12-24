"""Schemas for adjustments, and for the exception to negative stock (D-163)."""

import uuid
from typing import Annotated, Final

from pydantic import Field

from app.modules.inventory.enums import AdjustmentReason
from app.modules.inventory.schemas.moves import LotSummary, StockedProduct, StockPlace
from app.modules.inventory.schemas.operations import (
    MAX_LINES,
    MAX_QUANTITY,
    LabelNumber,
    OperationNote,
    StockQuantity,
    UnitCost,
)
from app.modules.inventory.schemas.requests import RequestRead
from app.modules.inventory.schemas.warehouses import WarehouseSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.money import DecimalText, Money, PlainDecimal

# Left out without `inventory.valuation.view`.
ADJUSTMENT_COST_FIELDS: Final = frozenset({"unit_cost"})

type Difference = Annotated[
    DecimalText,
    Field(
        ge=-MAX_QUANTITY,
        le=MAX_QUANTITY,
        decimal_places=4,
        description="In the product's unit: found with a plus, missing with a minus",
    ),
]


class AdjustmentLine(RequestSchema):
    product_id: uuid.UUID
    location_id: uuid.UUID
    quantity: Difference
    lot_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by lot, and only then"
    )
    serial_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by serial number: one item for each line"
    )
    unit_cost: UnitCost | None = Field(
        default=None,
        description="Of what was found, in the organization's base currency. Needs "
        "`inventory.valuation.view`. Without it, it comes in at its average cost",
    )


class StockAdjustmentCreate(RequestSchema):
    warehouse_id: uuid.UUID
    reason: AdjustmentReason = Field(
        description="`damage` and `loss` only take out, `found` only brings in, and a count alone "
        "gives `count`"
    )
    note: OperationNote | None = None
    lines: list[AdjustmentLine] = Field(min_length=1, max_length=MAX_LINES)


class StockAdjustmentListItem(RequestRead):
    id: uuid.UUID
    number: str
    warehouse: WarehouseSummary
    reason: AdjustmentReason
    note: str | None
    count_id: uuid.UUID | None


class StockAdjustmentLineRead(ResponseSchema):
    id: uuid.UUID
    product: StockedProduct
    location: StockPlace
    lot_number: str | None
    serial_number: str | None
    quantity: PlainDecimal
    unit_cost: Money | None = Field(description="Null where the average cost is taken")


class StockAdjustmentRead(StockAdjustmentListItem):
    lines: list[StockAdjustmentLineRead]
    operation_id: uuid.UUID | None = Field(description="What carried it out, once approved")


class NegativeStockExceptionCreate(RequestSchema):
    """How far below zero issues may take a product in one bin. Never one with serial numbers."""

    product_id: uuid.UUID
    location_id: uuid.UUID
    lot_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by lot, and only then"
    )
    quantity: StockQuantity
    reason: OperationNote


class NegativeStockExceptionRead(RequestRead):
    id: uuid.UUID
    product: StockedProduct
    lot: LotSummary | None
    location: StockPlace
    quantity: PlainDecimal
    reason: str
