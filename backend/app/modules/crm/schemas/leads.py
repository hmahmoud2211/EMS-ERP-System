"""Schemas for leads (D-122)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.crm.enums import LeadStatus, StageOutcome
from app.modules.crm.schemas.catalogs import CrmEntrySummary
from app.modules.crm.schemas.customers import CustomerSummary, Notes
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, Email, Name, Phone, ShortText
from app.shared.schemas.money import DecimalText, Money

type EstimatedValue = Annotated[
    DecimalText, Field(ge=0, max_digits=19, decimal_places=4, description="With its currency")
]
type DisqualifyReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class _Details(RequestSchema):
    company_name: Name | None = None
    contact_name: Name | None = None
    job_title: ShortText | None = None
    email: Email | None = None
    phone: Phone | None = None
    city: ShortText | None = None
    source_id: uuid.UUID | None = None
    estimated_value: EstimatedValue | None = None
    currency_code: CurrencyCode | None = None
    notes: Notes | None = None
    customer_id: uuid.UUID | None = Field(
        default=None, description="For a need of somebody who is a customer already"
    )


class LeadCreate(_Details):
    """It names a company, a person, or a customer."""

    subject: Name = Field(description="What they need, in a few words")
    owner_user_id: uuid.UUID | None = Field(
        default=None, description="Who follows it up. By default the caller"
    )


class LeadUpdate(_Details, UpdateSchema):
    """Until it is qualified or disqualified."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"subject", "owner_user_id"})

    subject: Name | None = None
    owner_user_id: uuid.UUID | None = None


class LeadDisqualify(ActionRequest):
    reason: DisqualifyReason


class LeadQualify(ActionRequest):
    """What was left out comes from the lead."""

    customer_id: uuid.UUID | None = Field(
        default=None, description="Whom it is for. Left out, the lead becomes a new customer"
    )
    allow_same_name: bool = Field(
        default=False, description="Add the customer although one of this name is kept already"
    )
    title: Name | None = Field(default=None, description="The opportunity's")
    stage_id: uuid.UUID | None = Field(default=None, description="By default the first one")
    expected_close_on: Day | None = None


class LeadSummary(ResponseSchema):
    id: uuid.UUID
    number: str
    subject: str


class LeadListItem(LeadSummary):
    status: LeadStatus
    company_name: str | None
    contact_name: str | None
    source: CrmEntrySummary | None
    owner: UserSummary | None
    value: Money | None
    version: int
    created_at: datetime
    updated_at: datetime


class LeadOpportunity(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    outcome: StageOutcome
    expected_close_on: date | None


class LeadRead(LeadListItem):
    job_title: str | None
    email: str | None
    phone: str | None
    city: str | None
    notes: str | None
    disqualified_reason: str | None
    customer: CustomerSummary | None
    opportunity: LeadOpportunity | None
    # Whether the caller's permissions cover this one.
    can_update: bool
    can_qualify: bool
    can_delete: bool
