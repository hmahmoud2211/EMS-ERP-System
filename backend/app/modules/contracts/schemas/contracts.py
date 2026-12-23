"""Schemas for contracts (D-130).

A contract is converted once from an accepted quotation or an awarded tender, copying what was
agreed. Its terms and milestones change before it goes for approval, or once it came back; an
approved contract changes only through an accepted variation. The owner changes at any time.
"""

import uuid
from datetime import date, datetime
from typing import ClassVar

from pydantic import Field

from app.modules.approvals.interface import RecordApproval
from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.schemas.common import (
    ContractNote,
    ContractRemindDays,
    Percent,
    Terms,
    Value,
)
from app.modules.contracts.schemas.guarantees import GuaranteeRead
from app.modules.contracts.schemas.milestones import MilestoneRead
from app.modules.contracts.schemas.variations import AmendmentRead
from app.modules.crm.interface import CustomerSummary, OpportunitySummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name
from app.shared.schemas.money import Money, PlainDecimal


class _Terms(RequestSchema):
    starts_on: Day | None = None
    ends_on: Day | None = None
    advance_percent: Percent | None = Field(default=None, description="Of the value")
    retention_percent: Percent | None = Field(
        default=None, description="Held back from each invoice until the warranty ends"
    )
    warranty_months: int | None = Field(default=None, ge=0, le=120, description="From completion")
    warranty_remind_days_before: ContractRemindDays | None = None


class CustomerContractCreate(_Terms):
    """Converts an accepted quotation, or an awarded tender, once: one of the two (`422` naming
    `tender_id` for both). The customer,
    the opportunity, the owner, the currency, the value before tax, the tax percentage, the
    expected cost, and the payment terms are copied from it."""

    quotation_id: uuid.UUID | None = Field(default=None, description="Its revision was accepted")
    tender_id: uuid.UUID | None = Field(default=None, description="It was awarded")
    title: Name | None = Field(default=None, description="By default the source's")
    owner_user_id: uuid.UUID | None = Field(
        default=None, description="By default the source's owner"
    )


class CustomerContractUpdate(_Terms, UpdateSchema):
    """The owner at any time; the rest while it is a draft or returned
    (`409 contracts.contract_locked`)."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {
            "title",
            "owner_user_id",
            "value",
            "advance_percent",
            "retention_percent",
            "warranty_months",
        }
    )

    title: Name | None = None
    owner_user_id: uuid.UUID | None = None
    value: Value | None = Field(default=None, description="Before tax")
    payment_terms: Terms | None = None


class ContractSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="One of the organization's for contracts, if it has several"
    )


class ContractWithdraw(ActionRequest):
    comment: ContractNote | None = None


class ContractSign(ActionRequest):
    """By default today; not in the future, nor before its approval."""

    signed_on: Day | None = None


class ContractComplete(ActionRequest):
    """By default today; not in the future, nor before it was signed. The warranty runs from it."""

    completed_on: Day | None = None


class ContractTerminate(ActionRequest):
    terminated_on: Day | None = Field(default=None, description="By default today")
    reason: ContractNote


class CustomerContractListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    status: ContractStatus
    customer: CustomerSummary
    opportunity: OpportunitySummary | None
    owner: UserSummary | None
    value: Money = Field(description="Before tax")
    starts_on: date | None
    ends_on: date | None
    version: int
    created_at: datetime
    updated_at: datetime


class SourceSummary(ResponseSchema):
    """What it was converted from."""

    quotation_id: uuid.UUID | None
    revision_no: int | None
    tender_id: uuid.UUID | None


class CustomerContractRead(CustomerContractListItem):
    source: SourceSummary
    currency_code: str
    tax_percent: PlainDecimal | None
    payment_terms: str | None
    advance_percent: PlainDecimal
    advance: Money
    retention_percent: PlainDecimal
    retention: Money
    warranty_months: int
    warranty_remind_days_before: int | None
    warranty_ends_on: date | None
    approved_at: datetime | None
    signed_on: date | None
    completed_on: date | None
    terminated_on: date | None
    termination_reason: str | None
    milestones: list[MilestoneRead]
    milestones_total: Money = Field(description="Equal to the value before approval")
    guarantees: list[GuaranteeRead]
    amendments: list[AmendmentRead]
    approval: RecordApproval | None = Field(description="Its latest, whatever became of it")
    # Left out without `contracts.financials.view`.
    expected_cost: PlainDecimal | None = None
    margin: PlainDecimal | None = Field(default=None, description="The value less the cost")
    margin_percent: PlainDecimal | None = None
    can_update: bool
    can_delete: bool
    can_manage_variations: bool
    can_answer_variations: bool
    can_see_financials: bool


FINANCIAL_FIELDS: frozenset[str] = frozenset({"expected_cost", "margin", "margin_percent"})
