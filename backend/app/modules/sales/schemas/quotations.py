"""Schemas for quotations and their revisions (D-126).

A quotation's own fields are its customer, the opportunity it is for, and its owner. What the
customer is offered is its current revision's: the title, whom it is addressed to, the currency,
the terms, and the bill of quantities. Those change while the revision is a draft or returned.
"""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.crm.interface import ContactSummary, CustomerSummary, OpportunitySummary
from app.modules.sales.enums import RevisionStatus
from app.modules.sales.models.quotations import (
    ANSWER_MAX_LENGTH,
    NOTES_MAX_LENGTH,
    TERMS_MAX_LENGTH,
)
from app.modules.sales.schemas.boq import SectionRead, UnitAmount
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, Name
from app.shared.schemas.money import DecimalText, Money, PlainDecimal

type Percent = Annotated[DecimalText, Field(ge=0, le=100, max_digits=5, decimal_places=2)]
type TermsText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TERMS_MAX_LENGTH)
]
type Notes = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTES_MAX_LENGTH)
]
type AnswerNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ANSWER_MAX_LENGTH)
]


class _Terms(RequestSchema):
    contact_id: uuid.UUID | None = Field(default=None, description="One of the customer's")
    valid_until: Day | None = Field(default=None, description="Needed to send it for approval")
    discount_percent: Percent | None = Field(default=None, description="Or `discount_amount`")
    discount_amount: UnitAmount | None = Field(default=None, description="Or `discount_percent`")
    tax_percent: Percent | None = Field(
        default=None, description="As whoever prepares it enters it: nothing is proposed"
    )
    payment_terms: TermsText | None = None
    delivery_terms: TermsText | None = None
    notes: Notes | None = Field(default=None, description="The scope, and what it leaves out")


class QuotationCreate(_Terms):
    """Its first revision, a draft without lines."""

    customer_id: uuid.UUID
    opportunity_id: uuid.UUID | None = Field(
        default=None, description="An open one of the customer's"
    )
    owner_user_id: uuid.UUID | None = Field(default=None, description="By default the caller")
    title: Name
    currency_code: CurrencyCode


class QuotationUpdate(_Terms, UpdateSchema):
    """The owner and the opportunity at any time; the rest while the current revision is a draft
    or returned (`409 sales.revision_locked`)."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"owner_user_id", "title", "currency_code"})

    owner_user_id: uuid.UUID | None = None
    opportunity_id: uuid.UUID | None = None
    title: Name | None = None
    currency_code: CurrencyCode | None = None


class QuotationSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="When the organization has several for quotations"
    )


class QuotationWithdraw(ActionRequest):
    comment: AnswerNote | None = None


class QuotationSend(ActionRequest):
    sent_on: Day | None = Field(default=None, description="By default today")


class QuotationAnswer(ActionRequest):
    """What the customer said, and on what day: by default today, and not before it was sent.
    Accepting also needs the day to be within the revision's validity."""

    answered_on: Day | None = None
    note: AnswerNote | None = None


class QuotationRevise(ActionRequest):
    """A new draft revision, copied from the current one, which stays as it is, read-only."""


class RevisionSummary(ResponseSchema):
    revision_no: int
    status: RevisionStatus
    title: str
    currency_code: str
    subtotal: PlainDecimal
    discount_total: PlainDecimal
    tax_total: PlainDecimal
    total: PlainDecimal
    valid_until: date | None
    submitted_at: datetime | None
    approved_at: datetime | None
    sent_on: date | None
    answered_on: date | None
    created_by: UserSummary | None
    created_at: datetime


class RevisionList(ResponseSchema):
    """The newest first."""

    items: list[RevisionSummary]


class RevisionRead(RevisionSummary):
    contact: ContactSummary | None
    discount_percent: PlainDecimal | None
    discount_amount: PlainDecimal | None
    tax_percent: PlainDecimal | None
    payment_terms: str | None
    delivery_terms: str | None
    notes: str | None
    answer_note: str | None
    sections: list[SectionRead]
    # Left out without `sales.quotations.cost_view`.
    cost_total: PlainDecimal | None = None
    margin: PlainDecimal | None = Field(default=None, description="Net of discount, less costs")
    margin_percent: PlainDecimal | None = Field(default=None, description="Of the net value")
    uncosted_lines: int | None = Field(default=None, description="Left out of the margin")


REVISION_COST_FIELDS: frozenset[str] = frozenset(
    {"cost_total", "margin", "margin_percent", "uncosted_lines"}
)


class QuotationListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    status: RevisionStatus
    revision_no: int
    customer: CustomerSummary
    opportunity: OpportunitySummary | None
    owner: UserSummary | None
    total: Money
    valid_until: date | None
    version: int
    created_at: datetime
    updated_at: datetime


class QuotationRead(QuotationListItem):
    revision: RevisionRead = Field(description="The current one")
    approval: RecordApproval | None = Field(description="Of the current revision")
    can_update: bool
    can_delete: bool
    can_see_costs: bool
