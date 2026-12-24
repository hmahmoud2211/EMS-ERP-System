"""Schemas for receipts, issues, transfers, and returns (D-162).

An operation is recorded whole or not at all, and never changes. Lots and serial numbers are sent as
the label shows them, so a scanner can fill them in.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Final

from pydantic import Field, StringConstraints

from app.modules.inventory.enums import MoveKind
from app.modules.inventory.models.moves import NOTE_MAX_LENGTH
from app.modules.inventory.schemas.moves import StockMoveRead
from app.modules.inventory.schemas.warehouses import WarehouseSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day
from app.shared.schemas.money import DecimalText
from app.shared.schemas.sources import SourceRead

MAX_LINES: Final = 100
MAX_SERIALS: Final = 200
# Far above any real one. A value of one times the other is still exact.
MAX_QUANTITY: Final = Decimal(10**9)
MAX_UNIT_COST: Final = Decimal(10**12)

# Printable ASCII, as a label's barcode holds. Upper and lower case are two numbers.
type LabelNumber = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[\x20-\x7E]+$"
    ),
]
type StockQuantity = Annotated[
    DecimalText,
    Field(gt=0, le=MAX_QUANTITY, decimal_places=4, description="In the product's unit"),
]
type UnitCost = Annotated[DecimalText, Field(ge=0, le=MAX_UNIT_COST, decimal_places=4)]
type OperationNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_MAX_LENGTH)
]


class _Line(RequestSchema):
    product_id: uuid.UUID
    quantity: StockQuantity
    lot_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by lot, and only then"
    )
    serial_numbers: list[LabelNumber] = Field(
        default_factory=list,
        max_length=MAX_SERIALS,
        description="Of a product tracked by serial number: as many as the quantity",
    )


class ReceiptLine(_Line):
    location_id: uuid.UUID
    expires_on: Day | None = Field(default=None, description="Of the lot")
    unit_cost: UnitCost | None = Field(
        default=None,
        description="In the organization's base currency. Needs `inventory.valuation.view`. "
        "Without it, the product comes in at its average cost",
    )


class IssueLine(_Line):
    location_id: uuid.UUID
    reservation_id: uuid.UUID | None = Field(
        default=None, description="What was kept for it: of this product, in this bin"
    )


class TransferLine(_Line):
    from_location_id: uuid.UUID
    to_location_id: uuid.UUID


class ReturnLine(RequestSchema):
    """What an issue took, or a part of it. The lot or the serial number is the issue's."""

    move_id: uuid.UUID = Field(description="A move of an issue")
    quantity: StockQuantity
    location_id: uuid.UUID = Field(description="The bin it goes to")


class _Operation(RequestSchema):
    warehouse_id: uuid.UUID
    note: OperationNote | None = None


class StockReceiptCreate(_Operation):
    """What came in without a purchase order, such as the first stock."""

    lines: list[ReceiptLine] = Field(min_length=1, max_length=MAX_LINES)


class StockIssueCreate(_Operation):
    lines: list[IssueLine] = Field(min_length=1, max_length=MAX_LINES)


class StockTransferCreate(_Operation):
    """Between two bins, of one warehouse or of two that the caller's grant reaches."""

    to_warehouse_id: uuid.UUID
    lines: list[TransferLine] = Field(min_length=1, max_length=MAX_LINES)


class StockReturnCreate(_Operation):
    """`warehouse_id` is where it comes back to, which may be another than the one it left."""

    lines: list[ReturnLine] = Field(min_length=1, max_length=MAX_LINES)


class StockOperationListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    kind: MoveKind
    warehouse: WarehouseSummary
    to_warehouse: WarehouseSummary | None
    note: str | None
    adjustment_id: uuid.UUID | None = Field(description="Of an adjustment: what was approved")
    source: SourceRead | None = Field(description="What it was recorded for, if anything")
    created_by: UserSummary | None
    created_at: datetime


class StockOperationRead(StockOperationListItem):
    moves: list[StockMoveRead]


class LotRead(ResponseSchema):
    id: uuid.UUID
    product_id: uuid.UUID
    number: str
    expires_on: date | None
    created_at: datetime
