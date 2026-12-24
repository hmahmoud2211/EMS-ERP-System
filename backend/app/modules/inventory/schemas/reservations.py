"""Schemas for stock kept for something (D-163)."""

import uuid
from datetime import datetime

from pydantic import Field

from app.modules.inventory.enums import ReservationStatus
from app.modules.inventory.schemas.moves import (
    LotSummary,
    SerialSummary,
    StockedProduct,
    StockPlace,
)
from app.modules.inventory.schemas.operations import LabelNumber, OperationNote, StockQuantity
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.money import PlainDecimal
from app.shared.schemas.sources import SourceRead, SourceRef


class StockReservationCreate(RequestSchema):
    """Some of what is in one bin. It names the record it is for, or says so in the note."""

    product_id: uuid.UUID
    location_id: uuid.UUID
    quantity: StockQuantity
    lot_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by lot, and only then"
    )
    serial_number: LabelNumber | None = Field(
        default=None, description="Of a product tracked by serial number, and only then"
    )
    source: SourceRef | None = None
    note: OperationNote | None = None


class StockReservationRead(ResponseSchema):
    id: uuid.UUID
    product: StockedProduct
    lot: LotSummary | None
    serial: SerialSummary | None
    location: StockPlace
    quantity: PlainDecimal
    issued_quantity: PlainDecimal = Field(description="How much of it was issued to what it is for")
    status: ReservationStatus
    source: SourceRead | None
    note: str | None
    created_by: UserSummary | None
    version: int
    created_at: datetime
