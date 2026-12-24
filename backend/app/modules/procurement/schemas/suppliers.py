"""Schemas for suppliers (D-166)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.enums import SupplierApproval
from app.modules.procurement.models.suppliers import (
    APPROVAL_NOTE_MAX_LENGTH,
    DAYS_RANGE,
    NOTES_MAX_LENGTH,
)
from app.modules.procurement.schemas.categories import SupplierCategorySummary
from app.modules.procurement.schemas.contacts import SupplierContactRead
from app.modules.procurement.schemas.evaluations import SupplierPerformance
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import (
    Address,
    CountryCode,
    CurrencyCode,
    Email,
    Name,
    Phone,
    RegistrationNumber,
    ShortText,
    Website,
)

MAX_CATEGORIES = 20

DayCount = Annotated[int, Field(ge=DAYS_RANGE[0], le=DAYS_RANGE[1])]
_Notes = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTES_MAX_LENGTH)
]
_ApprovalNote = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=APPROVAL_NOTE_MAX_LENGTH),
]
_CategoryIds = Annotated[list[uuid.UUID], Field(max_length=MAX_CATEGORIES)]


class _Details(RequestSchema):
    name_en: Name | None = None
    name_ar: Name | None = None
    tax_registration_no: RegistrationNumber | None = None
    commercial_registration_no: RegistrationNumber | None = None
    email: Email | None = None
    phone: Phone | None = None
    website: Website | None = None
    country_code: CountryCode | None = None
    city: ShortText | None = None
    address: Address | None = None
    currency_code: CurrencyCode | None = Field(
        default=None, description="What it usually asks to be paid in, if not the base currency"
    )
    payment_terms_days: DayCount | None = Field(
        default=None, description="How many days after its invoice it is paid"
    )
    payment_terms_note: Address | None = Field(
        default=None, description="What else was agreed, such as a part in advance"
    )
    lead_time_days: DayCount | None = Field(
        default=None, description="How many days it usually takes from an order"
    )
    notes: _Notes | None = None
    allow_same_name: bool = Field(
        default=False, description="Keep it although a supplier of this name is kept already"
    )


class SupplierCreate(_Details):
    """At least one name is required."""

    category_ids: _CategoryIds = Field(default_factory=list)


class SupplierUpdate(_Details, UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"category_ids"})

    category_ids: _CategoryIds | None = Field(
        default=None, description="Every category it is in: it leaves the others"
    )


class SupplierApprove(ActionRequest):
    note: _ApprovalNote | None = None


class SupplierRefuse(ActionRequest):
    note: _ApprovalNote = Field(description="Why it isn't on the approved list")


class SupplierSummary(ResponseSchema):
    id: uuid.UUID
    number: str
    name_en: str | None
    name_ar: str | None


class SupplierListItem(SupplierSummary):
    categories: list[SupplierCategorySummary]
    phone: str | None
    city: str | None
    country_code: str | None
    approval_status: SupplierApproval
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class SupplierRead(SupplierListItem):
    tax_registration_no: str | None
    commercial_registration_no: str | None
    email: str | None
    website: str | None
    address: str | None
    currency_code: str | None
    payment_terms_days: int | None
    payment_terms_note: str | None
    lead_time_days: int | None
    notes: str | None
    approval_decided_at: datetime | None
    approval_decided_by: UserSummary | None
    approval_note: str | None
    primary_contact: SupplierContactRead | None
    performance: SupplierPerformance | None
    # What the caller's permissions let them do with it.
    can_manage: bool
    can_approve: bool
    can_view_prices: bool
    can_manage_bank_accounts: bool
