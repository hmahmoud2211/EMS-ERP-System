"""Schemas for what suppliers quote, and their comparison (D-168)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.procurement.enums import RfqStatus, SupplierApproval
from app.modules.procurement.models.quotations import QUOTATION_NOTES_MAX_LENGTH
from app.modules.procurement.schemas.prices import MAX_PRICE
from app.modules.procurement.schemas.requests import MAX_LINES, PurchaseLineText
from app.modules.procurement.schemas.rfqs import RfqLineRead, RfqSupplierRead, SelectionRead
from app.modules.procurement.schemas.suppliers import DayCount, SupplierSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, ShortText
from app.shared.schemas.money import DecimalText, Money, PlainDecimal

type QuotedPrice = Annotated[DecimalText, Field(ge=0, le=MAX_PRICE, decimal_places=4)]
type QuotationNotes = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=QUOTATION_NOTES_MAX_LENGTH),
]


class SupplierQuotationLineWrite(RequestSchema):
    rfq_line_id: uuid.UUID
    unit_price: QuotedPrice = Field(description="For one of the line's unit, before tax")
    note: PurchaseLineText | None = Field(default=None, description="Such as the make offered")


type SupplierQuotationLines = Annotated[
    list[SupplierQuotationLineWrite], Field(min_length=1, max_length=MAX_LINES)
]


class SupplierQuotationCreate(RequestSchema):
    """What a supplier that was asked answered. A line left out wasn't quoted."""

    rfq_id: uuid.UUID
    supplier_id: uuid.UUID
    reference: ShortText | None = Field(default=None, description="The supplier's number for it")
    received_on: Day
    valid_until: Day | None = Field(default=None, description="The last day it holds")
    currency_code: CurrencyCode
    delivery_cost: QuotedPrice = Field(
        default=Decimal(0), description="For everything, beside the prices"
    )
    lead_time_days: DayCount | None = None
    payment_terms_days: DayCount | None = None
    notes: QuotationNotes | None = None
    lines: SupplierQuotationLines


class SupplierQuotationUpdate(UpdateSchema):
    """Until one of the quotations is selected."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"received_on", "currency_code", "delivery_cost", "lines"}
    )

    reference: ShortText | None = None
    received_on: Day | None = None
    valid_until: Day | None = None
    currency_code: CurrencyCode | None = None
    delivery_cost: QuotedPrice | None = None
    lead_time_days: DayCount | None = None
    payment_terms_days: DayCount | None = None
    notes: QuotationNotes | None = None
    lines: SupplierQuotationLines | None = Field(default=None, description="All of them")


class SupplierQuotationListItem(ResponseSchema):
    id: uuid.UUID
    rfq_id: uuid.UUID
    supplier: SupplierSummary
    reference: str | None
    received_on: date
    valid_until: date | None
    total: Money = Field(description="With the delivery, before tax")
    version: int
    created_at: datetime
    updated_at: datetime


class SupplierQuotationLineRead(ResponseSchema):
    rfq_line_id: uuid.UUID
    unit_price: PlainDecimal
    amount: PlainDecimal = Field(description="For the quantity that was asked for")
    note: str | None


class SupplierQuotationRead(SupplierQuotationListItem):
    currency_code: str
    delivery_cost: PlainDecimal
    lines_total: PlainDecimal
    lead_time_days: int | None
    payment_terms_days: int | None
    notes: str | None
    lines: list[SupplierQuotationLineRead]


class ComparedLine(SupplierQuotationLineRead):
    compared_amount: PlainDecimal | None
    is_lowest: bool


class ComparedQuotation(SupplierQuotationListItem):
    """One column of the comparison."""

    lines: list[ComparedLine]
    delivery_cost: PlainDecimal
    compared_total: PlainDecimal | None
    is_complete: bool = Field(description="It has a price for every line")
    is_lowest: bool = Field(description="Among the complete ones. False while they can't be told")
    is_late: bool = Field(description="Received after the last day to answer")
    is_expired: bool = Field(description="On the day compared")
    lead_time_days: int | None
    payment_terms_days: int | None
    notes: str | None
    approval_status: SupplierApproval
    performance: str | None = Field(
        description="The supplier's overall score so far", examples=["4.3"]
    )


class QuotationComparison(ResponseSchema):
    """Side by side, in one currency: the one they all quote in, or the base currency at the rates
    of the day compared."""

    rfq_id: uuid.UUID
    version: int = Field(description="Send it with the selection")
    status: RfqStatus
    compared_on: date = Field(description="Today, or the day one was selected")
    currency_code: str | None = Field(description="Of what is compared. Null without quotations")
    currencies_without_rate: list[str] = Field(
        description="Their quotations aren't compared, and no lowest is named"
    )
    lines: list[RfqLineRead]
    quotations: list[ComparedQuotation]
    suppliers: list[RfqSupplierRead] = Field(description="All that were asked, also without one")
    selection: SelectionRead | None
    selection_reason: str | None
