"""Schemas for purchase requests (D-167)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.inventory.interface import NamedProduct, UnitSummary, WarehouseSummary
from app.modules.organizations.interface import DepartmentSummary
from app.modules.procurement.enums import BudgetCheck, PurchaseRequestStatus, RequestOrigin
from app.modules.procurement.models.requests import CANCEL_REASON_MAX_LENGTH, REASON_MAX_LENGTH
from app.modules.procurement.schemas.prices import MAX_PRICE, MAX_QUANTITY
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, Name
from app.shared.schemas.money import DecimalText, Money, PlainDecimal
from app.shared.schemas.sources import SourceRead, SourceRef

MAX_LINES: Final = 100
# What the lines may come to, so that it fits `numeric(19,4)`.
MAX_TOTAL: Final = Decimal(10**14)

type PurchaseLineText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]
type PurchaseReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]
type CancelReason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=CANCEL_REASON_MAX_LENGTH),
]
type WantedQuantity = Annotated[DecimalText, Field(gt=0, le=MAX_QUANTITY, decimal_places=4)]
type EstimatedPrice = Annotated[DecimalText, Field(ge=0, le=MAX_PRICE, decimal_places=4)]


class PurchaseRequestLineWrite(RequestSchema):
    """A product of the catalogue, or a description with its unit for what isn't in it."""

    product_id: uuid.UUID | None = None
    description: PurchaseLineText | None = None
    unit_id: uuid.UUID | None = Field(
        default=None, description="Of what is described. A product has its own"
    )
    quantity: WantedQuantity
    estimated_unit_price: EstimatedPrice | None = Field(
        default=None, description="What one is expected to cost, before tax"
    )
    note: PurchaseLineText | None = None


type PurchaseRequestLines = Annotated[
    list[PurchaseRequestLineWrite], Field(min_length=1, max_length=MAX_LINES)
]


class PurchaseRequestCreate(RequestSchema):
    """For a department, a warehouse, or a record of another module: exactly one of them."""

    title: Name
    reason: PurchaseReason | None = None
    department_id: uuid.UUID | None = Field(
        default=None, description="The caller's own, or one that their grant reaches"
    )
    warehouse_id: uuid.UUID | None = None
    source: SourceRef | None = None
    needed_by: Day | None = None
    currency_code: CurrencyCode = Field(description="Of the prices expected")
    lines: PurchaseRequestLines


class PurchaseRequestUpdate(UpdateSchema):
    """While it is a draft, or returned. One for something else is another request."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "currency_code", "lines"})

    title: Name | None = None
    reason: PurchaseReason | None = None
    needed_by: Day | None = None
    currency_code: CurrencyCode | None = None
    lines: PurchaseRequestLines | None = Field(
        default=None, description="All of them, in their order"
    )


class PurchaseRequestSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="One of the organization's for these, if it has several"
    )


class PurchaseRequestWithdraw(ActionRequest):
    comment: CancelReason | None = None


class PurchaseRequestCancel(ActionRequest):
    reason: CancelReason


class PurchaseRequestLineRead(ResponseSchema):
    id: uuid.UUID
    product: NamedProduct | None
    description: str | None
    unit: UnitSummary
    quantity: PlainDecimal
    estimated_unit_price: PlainDecimal | None
    note: str | None


class PurchaseRequestListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    origin: RequestOrigin
    department: DepartmentSummary | None
    warehouse: WarehouseSummary | None
    source: SourceRead | None
    requested_by: UserSummary | None
    needed_by: date | None
    estimated_total: Money | None = Field(
        description="Null while one of its lines has no expected price"
    )
    status: PurchaseRequestStatus
    budget_check: BudgetCheck | None = Field(description="Null until it is sent for approval")
    version: int
    created_at: datetime
    updated_at: datetime


class PurchaseRequestRead(PurchaseRequestListItem):
    reason: str | None
    currency_code: str
    lines: list[PurchaseRequestLineRead]
    submitted_at: datetime | None
    approved_at: datetime | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    approval: RecordApproval | None = Field(description="Its latest, whatever became of it")
    can_manage: bool = Field(description="Changing, sending, and cancelling it, as its status lets")
