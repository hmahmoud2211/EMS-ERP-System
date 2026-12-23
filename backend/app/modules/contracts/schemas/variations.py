"""Schemas for variation orders and the amendments they make (BUSINESS_WORKFLOWS G, D-130).

A variation changes the value (`amount`, negative to reduce it) or moves the end, or both. It goes
for internal approval with its cost estimate, then to the customer. Their acceptance amends the
contract.
"""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.contracts.enums import VariationStatus
from app.modules.contracts.models.variations import DESCRIPTION_MAX_LENGTH
from app.modules.contracts.schemas.common import Change, ContractNote, Value
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name
from app.shared.schemas.money import PlainDecimal

type VariationDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
type ExtensionDays = Annotated[int, Field(ge=0, le=3650)]


class VariationCreate(RequestSchema):
    title: Name
    description: VariationDescription | None = None
    amount: Change = Field(description="Added to the value; negative takes off it")
    extension_days: ExtensionDays = Field(default=0, description="Added to the end")
    cost_estimate: Value | None = Field(
        default=None, description="Needs `contracts.financials.view`. Required before approval"
    )
    bill_on: Day | None = Field(default=None, description="When the milestone it adds is due")


class VariationUpdate(UpdateSchema):
    """While it is a draft, or returned."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "amount", "extension_days"})

    title: Name | None = None
    description: VariationDescription | None = None
    amount: Change | None = None
    extension_days: ExtensionDays | None = None
    cost_estimate: Value | None = None
    bill_on: Day | None = None


class VariationSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="One of the organization's for variations, if it has several"
    )


class VariationWithdraw(ActionRequest):
    comment: ContractNote | None = None


class VariationAnswer(ActionRequest):
    """By default today; not in the future, nor before its internal approval."""

    answered_on: Day | None = None
    note: ContractNote | None = None


class VariationRead(ResponseSchema):
    id: uuid.UUID
    contract_id: uuid.UUID
    number: str = Field(description="The contract's number and its own")
    variation_no: int
    title: str
    description: str | None
    amount: PlainDecimal
    extension_days: int
    # Left out without `contracts.financials.view`.
    cost_estimate: PlainDecimal | None = None
    bill_on: date | None
    status: VariationStatus
    submitted_at: datetime | None
    approved_at: datetime | None
    answered_on: date | None
    answer_note: str | None
    version: int
    created_at: datetime


class VariationDetail(VariationRead):
    """One variation, as its page and its approvers read it."""

    contract_title: str
    currency_code: str = Field(description="The contract's: its amounts are in it")
    approval: RecordApproval | None = Field(description="Its latest, whatever became of it")
    can_manage: bool = Field(description="Changing it and sending it, while the contract is active")
    can_answer: bool = Field(description="Recording the customer's answer")


class AmendmentRead(ResponseSchema):
    id: uuid.UUID
    amendment_no: int
    variation_id: uuid.UUID
    value_before: PlainDecimal
    value_after: PlainDecimal
    ends_on_before: date | None
    ends_on_after: date | None
    made_on: date
