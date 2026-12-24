"""Schemas for purchase orders (D-169)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.inventory.interface import NamedProduct, UnitSummary, WarehouseSummary
from app.modules.procurement.enums import PriceBasis, PurchaseOrderStatus
from app.modules.procurement.models.orders import ORDER_NOTES_MAX_LENGTH
from app.modules.procurement.schemas.quotations import QuotedPrice
from app.modules.procurement.schemas.requests import (
    MAX_LINES,
    CancelReason,
    PurchaseLineText,
    WantedQuantity,
)
from app.modules.procurement.schemas.rfqs import RfqContact, RfqRequestSummary
from app.modules.procurement.schemas.suppliers import DayCount, SupplierSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Address, CurrencyCode, Day, Name, ShortText
from app.shared.schemas.money import Money, PlainDecimal

type OrderNotes = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ORDER_NOTES_MAX_LENGTH)
]


class PurchaseOrderLineWrite(RequestSchema):
    request_line_id: uuid.UUID = Field(description="Of the purchase request")
    quantity: WantedQuantity = Field(description="Up to what isn't ordered yet")
    unit_price: QuotedPrice | None = Field(
        default=None, description="Before tax. Null: as the quotation says, if there is one"
    )
    expected_on: Day | None = Field(default=None, description="Null: the order's day")
    note: PurchaseLineText | None = None


type PurchaseOrderLines = Annotated[
    list[PurchaseOrderLineWrite], Field(min_length=1, max_length=MAX_LINES)
]


class _Delivery(RequestSchema):
    contact_id: uuid.UUID | None = Field(default=None, description="One of the supplier's")
    warehouse_id: uuid.UUID | None = Field(default=None, description="Where it is delivered")
    delivery_address: Address | None = None
    delivery_terms: ShortText | None = Field(default=None, description="Such as an Incoterm")
    shipping_method: ShortText | None = None
    expected_on: Day | None = None
    payment_terms_note: Address | None = None
    notes: OrderNotes | None = None


class PurchaseOrderCreate(_Delivery):
    """From the selected quotation of `rfq_id`, or directly for the approved request
    `purchase_request_id`: exactly one of them. A quotation says the supplier, the currency, and
    what isn't given here."""

    rfq_id: uuid.UUID | None = None
    purchase_request_id: uuid.UUID | None = None
    title: Name | None = Field(default=None, description="Null: the purchase request's")
    supplier_id: uuid.UUID | None = None
    currency_code: CurrencyCode | None = None
    delivery_cost: QuotedPrice | None = None
    payment_terms_days: DayCount | None = None
    lines: PurchaseOrderLines | None = Field(
        default=None, description="Null: all that was quoted and isn't ordered yet"
    )


class PurchaseOrderUpdate(_Delivery, UpdateSchema):
    """While it is a draft, or returned. Once approved, only `contact_id`, `expected_on`,
    `shipping_method`, and `tracking_reference` change; the rest is another revision."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "delivery_cost", "lines"})

    title: Name | None = None
    delivery_cost: QuotedPrice | None = None
    payment_terms_days: DayCount | None = None
    tracking_reference: ShortText | None = None
    lines: PurchaseOrderLines | None = Field(default=None, description="All of them")


class PurchaseOrderSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="One of the organization's for these, if it has several"
    )


class PurchaseOrderWithdraw(ActionRequest):
    comment: CancelReason | None = None


class PurchaseOrderSend(ActionRequest):
    """The supplier has it. Nothing is transmitted to them by the system (Phase 9)."""


class PurchaseOrderRevise(ActionRequest):
    reason: CancelReason


class PurchaseOrderCancel(ActionRequest):
    reason: CancelReason


class PurchaseOrderClose(ActionRequest):
    """No more is expected, though not all of it came."""

    reason: CancelReason


class PurchaseOrderListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    supplier: SupplierSummary
    purchase_request: RfqRequestSummary
    status: PurchaseOrderStatus
    revision_no: int
    expected_on: date | None
    total: Money | None = Field(description="Before tax. Null without the right to see prices")
    version: int
    created_at: datetime
    updated_at: datetime


class PurchaseOrderLineRead(ResponseSchema):
    id: uuid.UUID
    request_line_id: uuid.UUID
    product: NamedProduct | None
    description: str | None
    unit: UnitSummary
    quantity: PlainDecimal
    received_quantity: PlainDecimal = Field(description="What came and didn't go back")
    billed_quantity: PlainDecimal = Field(description="By invoices that were accepted")
    expected_on: date | None
    note: str | None
    unit_price: PlainDecimal | None
    amount: PlainDecimal | None
    quoted_unit_price: PlainDecimal | None = Field(description="Of the selected quotation")


class PurchaseOrderRevisionLine(ResponseSchema):
    request_line_id: uuid.UUID
    quantity: PlainDecimal
    unit_price: PlainDecimal


class PurchaseOrderRevisionRead(ResponseSchema):
    """What it was before a change."""

    revision_no: int
    status: PurchaseOrderStatus
    total: Money
    lines: list[PurchaseOrderRevisionLine]
    reason: str
    changed_by: UserSummary | None
    created_at: datetime


class PurchaseOrderRead(PurchaseOrderListItem):
    quotation_id: uuid.UUID | None
    price_basis: PriceBasis
    made_by: UserSummary | None
    contact: RfqContact | None
    warehouse: WarehouseSummary | None
    delivery_address: str | None
    delivery_terms: str | None
    shipping_method: str | None
    tracking_reference: str | None
    payment_terms_days: int | None
    payment_terms_note: str | None
    notes: str | None
    lines: list[PurchaseOrderLineRead]
    # Null without the right to see prices, and the revisions are left out.
    delivery_cost: PlainDecimal | None
    lines_total: PlainDecimal | None
    committed: Money | None = Field(
        description="Of its last approved revision, less what was received"
    )
    revisions: list[PurchaseOrderRevisionRead]
    submitted_at: datetime | None
    approved_at: datetime | None
    approved_by: UserSummary | None
    sent_at: datetime | None
    closed_at: datetime | None
    close_reason: str | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    approval: RecordApproval | None = Field(description="Its latest, whatever became of it")
    can_manage: bool
    can_view_prices: bool


class CommitmentRead(ResponseSchema):
    """What approved orders still commit to, a sum for each currency."""

    items: list[Money]
