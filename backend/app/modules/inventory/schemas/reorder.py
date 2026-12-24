"""Schemas for the points where a product is ordered again (D-163)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.inventory.schemas.counts import CountedQuantity
from app.modules.inventory.schemas.moves import StockedProduct
from app.modules.inventory.schemas.operations import StockQuantity
from app.modules.inventory.schemas.warehouses import WarehouseSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.money import PlainDecimal


class ReorderRuleCreate(RequestSchema):
    product_id: uuid.UUID = Field(description="It never changes")
    warehouse_id: uuid.UUID = Field(description="It never changes")
    minimum_quantity: CountedQuantity
    reorder_point: CountedQuantity = Field(description="At least the minimum")
    reorder_quantity: StockQuantity | None = Field(default=None, description="How much to order")


class ReorderRuleUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"minimum_quantity", "reorder_point"})

    minimum_quantity: CountedQuantity | None = None
    reorder_point: CountedQuantity | None = None
    reorder_quantity: StockQuantity | None = None


class ReorderRuleRead(ResponseSchema):
    id: uuid.UUID
    product: StockedProduct
    warehouse: WarehouseSummary
    minimum_quantity: PlainDecimal
    reorder_point: PlainDecimal
    reorder_quantity: PlainDecimal | None
    available_quantity: PlainDecimal = Field(
        description="In the warehouse now, neither reserved nor damaged"
    )
    is_due: bool = Field(description="The available quantity is at the reorder point, or below")
    below_minimum: bool
    version: int
    created_at: datetime
    updated_at: datetime
