"""Schemas for tenders (D-129).

The owner changes at any time. The rest, the deadlines, and the offers change while the tender is
open: once it is handed in, it stays as it was handed in.
"""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import AwareDatetime, Field, StringConstraints

from app.modules.crm.interface import CustomerSummary, OpportunitySummary
from app.modules.sales.interface import QuotationOffer
from app.modules.tenders.enums import TenderKind, TenderStatus
from app.modules.tenders.models.tenders import (
    DESCRIPTION_MAX_LENGTH,
    NOTE_MAX_LENGTH,
    REFERENCE_MAX_LENGTH,
)
from app.modules.tenders.schemas.deadlines import DeadlineRead, DeadlineReminder
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, Name
from app.shared.schemas.money import DecimalText, Money

type TenderValue = Annotated[DecimalText, Field(ge=0, max_digits=19, decimal_places=4)]
type TenderReference = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REFERENCE_MAX_LENGTH)
]
type TenderDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
type TenderNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_MAX_LENGTH)
]


class _Details(RequestSchema):
    opportunity_id: uuid.UUID | None = Field(
        default=None, description="An open one of the issuer's"
    )
    reference: TenderReference | None = Field(default=None, description="The issuer's own number")
    description: TenderDescription | None = None
    estimated_value: TenderValue | None = Field(
        default=None, description="In the tender's currency"
    )


class TenderCreate(_Details):
    """Open, with its submission deadline. Another owner must be somebody whose tenders the
    caller may create."""

    kind: TenderKind
    title: Name
    customer_id: uuid.UUID = Field(description="The issuer")
    owner_user_id: uuid.UUID | None = Field(default=None, description="By default the caller")
    currency_code: CurrencyCode
    submission_due_at: AwareDatetime
    submission_remind_minutes_before: DeadlineReminder | None = None
    needs_technical_offer: bool = True
    needs_commercial_offer: bool = True


class TenderUpdate(_Details, UpdateSchema):
    """The owner at any time; the rest while it is open (`409 tenders.tender_closed`). The offers
    are a quotation to the issuer and one of the tender's own document links."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {
            "kind",
            "title",
            "owner_user_id",
            "currency_code",
            "submission_due_at",
            "needs_technical_offer",
            "needs_commercial_offer",
        }
    )

    kind: TenderKind | None = None
    title: Name | None = None
    owner_user_id: uuid.UUID | None = None
    currency_code: CurrencyCode | None = None
    submission_due_at: AwareDatetime | None = None
    needs_technical_offer: bool | None = None
    needs_commercial_offer: bool | None = None
    quotation_id: uuid.UUID | None = Field(default=None, description="The commercial offer")
    technical_link_id: uuid.UUID | None = Field(
        default=None, description="The technical offer: one of the tender's document links"
    )


class TenderSubmit(ActionRequest):
    """With the offers it asks for, by its deadline."""

    submitted_at: AwareDatetime | None = Field(
        default=None, description="By default now. Not in the future"
    )


class TenderOutcome(ActionRequest):
    """By default today. Not in the future, nor before it was handed in."""

    outcome_on: Day | None = None
    note: TenderNote | None = None


class TenderAward(TenderOutcome):
    awarded_value: TenderValue = Field(description="In the tender's currency")


class TenderDecline(ActionRequest):
    """Not bidding."""

    outcome_on: Day | None = None
    note: TenderNote = Field(description="Why not")


class TenderListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    kind: TenderKind
    title: str
    status: TenderStatus
    customer: CustomerSummary
    opportunity: OpportunitySummary | None
    owner: UserSummary | None
    reference: str | None
    estimated_value: Money | None
    submission_due_at: datetime
    version: int
    created_at: datetime
    updated_at: datetime


class TenderRead(TenderListItem):
    description: str | None
    currency_code: str
    needs_technical_offer: bool
    needs_commercial_offer: bool
    quotation_id: uuid.UUID | None
    commercial_offer: QuotationOffer | None = Field(
        description="The quotation, if the caller sees it"
    )
    technical_link_id: uuid.UUID | None
    submitted_at: datetime | None
    submitted_revision_no: int | None = Field(description="Of the quotation handed in")
    outcome_on: date | None
    outcome_note: str | None
    awarded_value: Money | None
    deadlines: list[DeadlineRead] = Field(description="The soonest first")
    created_by: UserSummary | None
    can_update: bool
    can_delete: bool
    can_submit: bool
    can_manage_documents: bool
