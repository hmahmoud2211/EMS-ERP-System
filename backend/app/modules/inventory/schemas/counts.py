"""Schemas for counts of a warehouse (D-163)."""

import uuid
from datetime import datetime
from typing import Annotated, Final

from pydantic import AwareDatetime, Field

from app.modules.inventory.enums import CountStatus, Tracking
from app.modules.inventory.schemas.moves import StockedProduct, StockPlace
from app.modules.inventory.schemas.operations import MAX_QUANTITY, LabelNumber, OperationNote
from app.modules.inventory.schemas.warehouses import WarehouseSummary
from app.modules.users.interface import UserSummary
from app.shared.models.second_person import DecisionStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.money import DecimalText, PlainDecimal

MAX_COUNTED: Final = 200

type CountedQuantity = Annotated[
    DecimalText,
    Field(ge=0, le=MAX_QUANTITY, decimal_places=4, description="In the product's unit"),
]


class InventoryCountCreate(RequestSchema):
    warehouse_id: uuid.UUID
    location_ids: list[uuid.UUID] = Field(
        default_factory=list, max_length=500, description="Empty for the whole warehouse"
    )
    note: OperationNote | None = None


class CountedLine(RequestSchema):
    product_id: uuid.UUID
    location_id: uuid.UUID = Field(description="Any bin of the warehouse")
    lot_number: LabelNumber | None = None
    serial_number: LabelNumber | None = None
    counted_quantity: CountedQuantity
    counted_at: AwareDatetime | None = Field(
        default=None,
        description="When it was seen, if the phone had no connection then. Left out: now. It is "
        "compared with what the ledger had at that moment, and is ignored where somebody counted "
        "the same place later",
    )


class CountLinesPut(RequestSchema):
    """What was seen. A place that was counted before is counted again, and one that isn't on the
    count yet is added to it."""

    lines: list[CountedLine] = Field(min_length=1, max_length=MAX_COUNTED)


class CountedProduct(StockedProduct):
    """With what a phone needs to find it by its barcode while it has no connection."""

    barcode: str | None
    tracking: Tracking


class CountLineRead(ResponseSchema):
    id: uuid.UUID
    product: CountedProduct
    location: StockPlace
    lot_number: str | None
    serial_number: str | None
    counted_quantity: PlainDecimal | None
    counted_at: datetime | None
    expected_quantity: PlainDecimal | None = Field(
        description="What the ledger said at that moment. Null while the count is open, so that "
        "nobody counts to it"
    )


class CountLinesRead(ResponseSchema):
    lines: list[CountLineRead]


class CountAdjustment(ResponseSchema):
    id: uuid.UUID
    number: str
    status: DecisionStatus


class InventoryCountListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    warehouse: WarehouseSummary
    status: CountStatus
    note: str | None
    created_by: UserSummary | None
    created_at: datetime
    completed_at: datetime | None
    version: int


class InventoryCountRead(InventoryCountListItem):
    line_count: int
    counted_line_count: int
    adjustment: CountAdjustment | None = Field(
        description="Of its differences, for somebody else to approve. Null without any"
    )
