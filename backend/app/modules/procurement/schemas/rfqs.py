"""Schemas for requests for quotation (D-168)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.inventory.interface import NamedProduct, UnitSummary
from app.modules.procurement.enums import PurchaseRequestStatus, RfqStatus, SupplierResponse
from app.modules.procurement.models.quotations import SELECTION_REASON_MAX_LENGTH
from app.modules.procurement.models.rfqs import RFQ_NOTES_MAX_LENGTH
from app.modules.procurement.schemas.requests import MAX_LINES, CancelReason, PurchaseLineText
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name
from app.shared.schemas.money import PlainDecimal

# As many as a comparison still shows side by side.
MAX_RFQ_SUPPLIERS: Final = 20

type RfqNotes = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=RFQ_NOTES_MAX_LENGTH)
]
type SelectionReason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=SELECTION_REASON_MAX_LENGTH),
]
type RfqLineIds = Annotated[list[uuid.UUID], Field(min_length=1, max_length=MAX_LINES)]


class RfqSupplierWrite(RequestSchema):
    supplier_id: uuid.UUID
    contact_id: uuid.UUID | None = Field(default=None, description="One of the supplier's")


class RfqCreate(RequestSchema):
    """For an approved purchase request: all of its lines, or some of them."""

    purchase_request_id: uuid.UUID
    title: Name | None = Field(default=None, description="Null: the purchase request's")
    notes: RfqNotes | None = Field(default=None, description="What the suppliers are told")
    respond_by: Day | None = None
    request_line_ids: RfqLineIds | None = Field(
        default=None, description="Of the purchase request. Null: all of them"
    )
    suppliers: Annotated[list[RfqSupplierWrite], Field(max_length=MAX_RFQ_SUPPLIERS)] = Field(
        default_factory=list
    )


class RfqUpdate(UpdateSchema):
    """While it is a draft. Once it is sent, only `respond_by` changes."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "request_line_ids"})

    title: Name | None = None
    notes: RfqNotes | None = None
    respond_by: Day | None = None
    request_line_ids: RfqLineIds | None = None


class RfqSend(ActionRequest):
    """The suppliers have it. Nothing is transmitted to them by the system (Phase 9)."""


class RfqCancel(ActionRequest):
    reason: CancelReason


class RfqSelect(ActionRequest):
    """`version` is the comparison's: a quotation written down since is a version conflict."""

    quotation_id: uuid.UUID
    reason: SelectionReason


class RfqDecline(RequestSchema):
    note: PurchaseLineText | None = None


class RfqRequestSummary(ResponseSchema):
    """The purchase request that it is for."""

    id: uuid.UUID
    number: str
    title: str
    status: PurchaseRequestStatus


class RfqListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    purchase_request: RfqRequestSummary
    respond_by: date | None
    status: RfqStatus
    supplier_count: int
    quotation_count: int
    version: int
    created_at: datetime
    updated_at: datetime


class RfqLineRead(ResponseSchema):
    """As the purchase request says it, without the price that was expected."""

    id: uuid.UUID
    request_line_id: uuid.UUID
    product: NamedProduct | None
    description: str | None
    unit: UnitSummary
    quantity: PlainDecimal
    note: str | None


class RfqContact(ResponseSchema):
    id: uuid.UUID
    name: str


class RfqSupplierRead(ResponseSchema):
    id: uuid.UUID
    supplier: SupplierSummary
    contact: RfqContact | None
    response: SupplierResponse
    quotation_id: uuid.UUID | None
    declined_at: datetime | None
    decline_note: str | None


class SelectionRead(ResponseSchema):
    """Why is told with the comparison, as it may name prices."""

    quotation_id: uuid.UUID
    supplier: SupplierSummary
    selected_by: UserSummary | None
    selected_at: datetime


class RfqRead(RfqListItem):
    notes: str | None
    lines: list[RfqLineRead]
    suppliers: list[RfqSupplierRead]
    sent_at: datetime | None
    closed_at: datetime | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    selection: SelectionRead | None
    # What the caller's permissions let them do with it.
    can_manage: bool
    can_view_prices: bool
    can_select: bool
