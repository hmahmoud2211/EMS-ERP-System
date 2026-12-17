"""Schemas for customers (D-121)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.crm.enums import CustomerKind
from app.modules.crm.models.customers import NOTES_MAX_LENGTH
from app.modules.crm.schemas.catalogs import CrmEntrySummary
from app.modules.crm.schemas.contacts import ContactRead
from app.modules.organizations.interface import RecordStatus
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import (
    Address,
    CountryCode,
    CurrencyCode,
    Email,
    Name,
    Phone,
    RegistrationNumber,
    ShortText,
)

type Notes = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTES_MAX_LENGTH)
]
type Website = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=200, pattern=r"^(https?://)?[^\s/@]+\.[^\s@]+$"
    ),
]


class _Details(RequestSchema):
    name_en: Name | None = None
    name_ar: Name | None = None
    segment_id: uuid.UUID | None = None
    tax_registration_no: RegistrationNumber | None = None
    commercial_registration_no: RegistrationNumber | None = None
    email: Email | None = None
    phone: Phone | None = None
    website: Website | None = None
    country_code: CountryCode | None = None
    city: ShortText | None = None
    address: Address | None = None
    currency_code: CurrencyCode | None = Field(
        default=None, description="What it is usually quoted in, if not the base currency"
    )
    notes: Notes | None = None
    allow_same_name: bool = Field(
        default=False, description="Keep it although a customer of this name is kept already"
    )


class CustomerCreate(_Details):
    """At least one name is required."""

    kind: CustomerKind = CustomerKind.COMPANY
    owner_user_id: uuid.UUID | None = Field(
        default=None, description="The account manager. By default the caller"
    )


class CustomerUpdate(_Details, UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"kind", "owner_user_id"})

    kind: CustomerKind | None = None
    owner_user_id: uuid.UUID | None = None


class CustomerSummary(ResponseSchema):
    id: uuid.UUID
    number: str
    kind: CustomerKind
    name_en: str | None
    name_ar: str | None


class CustomerListItem(CustomerSummary):
    segment: CrmEntrySummary | None
    owner: UserSummary | None
    phone: str | None
    city: str | None
    country_code: str | None
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class Satisfaction(ResponseSchema):
    """Over everything the customer was asked so far."""

    average: str = Field(examples=["4.3"])
    count: int


class CustomerRead(CustomerListItem):
    tax_registration_no: str | None
    commercial_registration_no: str | None
    email: str | None
    website: str | None
    address: str | None
    currency_code: str | None
    notes: str | None
    primary_contact: ContactRead | None
    satisfaction: Satisfaction | None
    # Whether the caller's permissions cover this one.
    can_update: bool
    can_delete: bool
