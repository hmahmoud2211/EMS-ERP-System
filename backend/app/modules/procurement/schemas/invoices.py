"""Schemas for suppliers' invoices, and for spreading their charges over goods (D-171)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field

from app.modules.inventory.interface import NamedProduct, UnitSummary
from app.modules.procurement.enums import (
    ChargeKind,
    MatchProblem,
    SpreadBasis,
    SupplierInvoiceStatus,
)
from app.modules.procurement.schemas.quotations import QuotedPrice
from app.modules.procurement.schemas.receipts import ReceiptNote, ReceivedOrder, ReturnedReceipt
from app.modules.procurement.schemas.requests import MAX_LINES, CancelReason, WantedQuantity
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema
from app.shared.schemas.fields import CurrencyCode, Day, ShortText
from app.shared.schemas.money import DecimalText, Money, PlainDecimal

type TolerancePercent = Annotated[DecimalText, Field(ge=0, le=100, decimal_places=2)]


class InvoicedGoodsWrite(RequestSchema):
    order_line_id: uuid.UUID
    quantity: WantedQuantity
    unit_price: QuotedPrice = Field(description="Before tax")


class InvoicedChargeWrite(RequestSchema):
    kind: ChargeKind
    amount: QuotedPrice = Field(description="Before tax")
    description: ReceiptNote | None = None


class SupplierInvoiceCreate(RequestSchema):
    """As the paper says. For an order, or for charges alone, such as a customs broker's."""

    supplier_invoice_no: ShortText = Field(description="The supplier's own number. Entered once")
    purchase_order_id: uuid.UUID | None = None
    supplier_id: uuid.UUID | None = Field(
        default=None, description="Of an invoice for no order, and only then"
    )
    invoice_date: Day
    due_date: Day | None = Field(
        default=None, description="Null: as the order's payment terms say, if they do"
    )
    currency_code: CurrencyCode = Field(description="The order's, if there is one")
    lines: list[InvoicedGoodsWrite] = Field(
        default_factory=list, max_length=MAX_LINES, description="Goods, only for an order"
    )
    charges: list[InvoicedChargeWrite] = Field(default_factory=list, max_length=MAX_LINES)
    tax_total: QuotedPrice
    total: QuotedPrice = Field(
        description="With tax. It may differ from the sum of the lines by their rounding"
    )
    note: ReceiptNote | None = None


class SupplierInvoiceMatch(ActionRequest):
    """Compares it again, with what came since and the tolerances of now."""


class SupplierInvoiceCancel(ActionRequest):
    reason: CancelReason


class ChargesSpread(ActionRequest):
    goods_receipt_ids: list[uuid.UUID] = Field(
        min_length=1, max_length=MAX_LINES, description="The order's, if the invoice is for one"
    )
    basis: SpreadBasis


class ChargesUndo(ActionRequest):
    """As if they had never been spread, for what is still in stock."""


class SupplierInvoiceListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    supplier_invoice_no: str
    supplier: SupplierSummary
    purchase_order: ReceivedOrder | None
    invoice_date: date
    due_date: date | None
    total: Money
    status: SupplierInvoiceStatus
    version: int
    created_at: datetime
    updated_at: datetime


class InvoicedGoodsRead(ResponseSchema):
    id: uuid.UUID
    order_line_id: uuid.UUID
    product: NamedProduct | None
    description: str | None
    unit: UnitSummary
    quantity: PlainDecimal
    unit_price: PlainDecimal
    amount: PlainDecimal
    ordered_unit_price: PlainDecimal
    received_quantity: PlainDecimal = Field(description="Of the order's line, by now")


class InvoicedChargeRead(ResponseSchema):
    id: uuid.UUID
    kind: ChargeKind
    description: str | None
    amount: PlainDecimal


class InvoiceProblem(ResponseSchema):
    """What didn't match when the invoice was last compared."""

    problem: MatchProblem
    order_line_id: uuid.UUID | None = Field(description="Null when it is about no goods")
    billed: PlainDecimal | None = Field(description="A quantity, a price, or an amount")
    expected: PlainDecimal | None = Field(description="Without the tolerance")


class LandedCostLineRead(ResponseSchema):
    receipt_line_id: uuid.UUID
    goods_receipt: ReturnedReceipt
    product: NamedProduct | None
    amount: PlainDecimal
    stock_value: PlainDecimal = Field(description="How much of it the stock is worth more")


class LandedCostRead(ResponseSchema):
    """The charges over the goods, in the base currency."""

    id: uuid.UUID
    basis: SpreadBasis
    exchange_rate: PlainDecimal
    total: Money
    spread_by: UserSummary | None
    created_at: datetime
    lines: list[LandedCostLineRead]


class SupplierInvoiceRead(SupplierInvoiceListItem):
    lines: list[InvoicedGoodsRead]
    charges: list[InvoicedChargeRead]
    lines_total: PlainDecimal
    tax_total: PlainDecimal
    rounding: PlainDecimal
    problems: list[InvoiceProblem]
    landed_cost: LandedCostRead | None = Field(description="Null until its charges are spread")
    note: str | None
    entered_by: UserSummary | None
    decided_by: UserSummary | None
    decided_at: datetime | None
    decision_note: str | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    can_manage: bool
    can_decide: bool = Field(description="On an exception, by somebody with no part in it")


class ProcurementSettingsUpdate(RequestSchema):
    quantity_tolerance_percent: TolerancePercent
    price_tolerance_percent: TolerancePercent = Field(description="For the delivery's cost too")


class ProcurementSettingsRead(ResponseSchema):
    """How much more than was received, or agreed on, an invoice may say and still match."""

    quantity_tolerance_percent: PlainDecimal
    price_tolerance_percent: PlainDecimal
