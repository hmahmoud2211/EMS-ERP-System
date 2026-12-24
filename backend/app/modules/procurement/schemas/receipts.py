"""Schemas for goods receipts, their inspections, and purchase returns (D-170)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Final

from pydantic import Field, StringConstraints

from app.modules.inventory.interface import (
    NamedProduct,
    StockPlace,
    UnitSummary,
    WarehouseSummary,
)
from app.modules.procurement.enums import PurchaseOrderStatus, ReturnReason
from app.modules.procurement.models.receipts import RECEIPT_NOTE_MAX_LENGTH
from app.modules.procurement.schemas.prices import MAX_QUANTITY
from app.modules.procurement.schemas.requests import MAX_LINES, WantedQuantity
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day, ShortText
from app.shared.schemas.money import DecimalText, PlainDecimal

MAX_SERIALS: Final = 200

type ReceiptNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=RECEIPT_NOTE_MAX_LENGTH)
]
# As a label's barcode holds it.
type GoodsLabel = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[\x20-\x7E]+$"
    ),
]
type InspectedQuantity = Annotated[DecimalText, Field(ge=0, le=MAX_QUANTITY, decimal_places=4)]


class _Goods(RequestSchema):
    location_id: uuid.UUID | None = Field(
        default=None, description="The bin. Of a product that is kept in stock, and only then"
    )
    serial_numbers: list[GoodsLabel] = Field(
        default_factory=list,
        max_length=MAX_SERIALS,
        description="Of a product tracked by serial number: as many as the quantity",
    )


class GoodsReceiptLineWrite(_Goods):
    order_line_id: uuid.UUID
    quantity: WantedQuantity = Field(description="Up to what is still expected")
    lot_number: GoodsLabel | None = Field(
        default=None, description="Of a product tracked by lot, and only then"
    )
    expires_on: Day | None = Field(default=None, description="Of the lot")


class GoodsReceiptCreate(RequestSchema):
    purchase_order_id: uuid.UUID
    warehouse_id: uuid.UUID | None = Field(
        default=None, description="Null: the one that the order is delivered to"
    )
    received_on: Day
    delivery_note: ShortText | None = Field(default=None, description="The supplier's number")
    note: ReceiptNote | None = None
    lines: list[GoodsReceiptLineWrite] = Field(
        min_length=1,
        max_length=MAX_LINES,
        description="A line of the order may be there several times: for another lot, or bin",
    )


class InspectionLineWrite(_Goods):
    """`location_id` and `serial_numbers` are those of what is rejected."""

    receipt_line_id: uuid.UUID
    accepted_quantity: InspectedQuantity
    rejected_quantity: InspectedQuantity
    finding: ReceiptNote | None = Field(default=None, description="Needed for what is rejected")


class QualityInspectionCreate(RequestSchema):
    inspected_on: Day
    note: ReceiptNote | None = None
    warehouse_id: uuid.UUID | None = Field(
        default=None, description="Where what is rejected is now. Null: where it came"
    )
    lines: list[InspectionLineWrite] = Field(min_length=1, max_length=MAX_LINES)


class PurchaseReturnLineWrite(_Goods):
    receipt_line_id: uuid.UUID
    quantity: WantedQuantity = Field(description="Up to what came and didn't go back yet")


class PurchaseReturnCreate(RequestSchema):
    goods_receipt_id: uuid.UUID
    returned_on: Day
    reason: ReturnReason = Field(description="`rejected` is an inspection's, and not chosen here")
    note: ReceiptNote | None = None
    warehouse_id: uuid.UUID | None = Field(
        default=None, description="Where the goods are now. Null: where they came"
    )
    lines: list[PurchaseReturnLineWrite] = Field(min_length=1, max_length=MAX_LINES)


class ReceivedOrder(ResponseSchema):
    """The order that the goods are of."""

    id: uuid.UUID
    number: str
    title: str
    status: PurchaseOrderStatus


class GoodsReceiptListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    purchase_order: ReceivedOrder
    supplier: SupplierSummary
    warehouse: WarehouseSummary | None
    received_on: date
    delivery_note: str | None
    created_at: datetime


class _GoodsRead(ResponseSchema):
    id: uuid.UUID
    product: NamedProduct | None
    description: str | None
    unit: UnitSummary
    quantity: PlainDecimal
    location: StockPlace | None
    serial_numbers: list[str]


class GoodsReceiptLineRead(_GoodsRead):
    order_line_id: uuid.UUID
    lot_number: str | None
    accepted_quantity: PlainDecimal
    rejected_quantity: PlainDecimal
    returned_quantity: PlainDecimal = Field(description="What was rejected too")
    unit_cost: PlainDecimal | None = Field(
        description="In the base currency, without what bringing it in cost. Null without the right"
        " to see prices"
    )
    landed_cost: PlainDecimal | None = Field(
        description="Of the whole line: freight, customs, and other charges spread over it since"
    )


class QualityInspectionLineRead(ResponseSchema):
    receipt_line_id: uuid.UUID
    accepted_quantity: PlainDecimal
    rejected_quantity: PlainDecimal
    finding: str | None


class QualityInspectionRead(ResponseSchema):
    id: uuid.UUID
    inspected_on: date
    inspected_by: UserSummary | None
    note: str | None
    purchase_return_id: uuid.UUID | None = Field(description="Of what it rejected")
    lines: list[QualityInspectionLineRead]
    created_at: datetime


class GoodsReceiptRead(GoodsReceiptListItem):
    received_by: UserSummary | None
    note: str | None
    stock_operation_id: uuid.UUID | None
    lines: list[GoodsReceiptLineRead]
    inspections: list[QualityInspectionRead]
    can_view_prices: bool


class ReturnedReceipt(ResponseSchema):
    id: uuid.UUID
    number: str


class PurchaseReturnListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    goods_receipt: ReturnedReceipt
    purchase_order: ReceivedOrder
    supplier: SupplierSummary
    returned_on: date
    reason: ReturnReason
    created_at: datetime


class PurchaseReturnLineRead(_GoodsRead):
    receipt_line_id: uuid.UUID
    lot_number: str | None


class PurchaseReturnRead(PurchaseReturnListItem):
    returned_by: UserSummary | None
    note: str | None
    warehouse: WarehouseSummary | None
    quality_inspection_id: uuid.UUID | None
    stock_operation_id: uuid.UUID | None
    lines: list[PurchaseReturnLineRead]
