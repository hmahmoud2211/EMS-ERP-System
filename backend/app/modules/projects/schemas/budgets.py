"""Schemas for the budget of a project (BUSINESS_WORKFLOWS A9, ACCOUNTING_RULES §6, D-137)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.projects.enums import CostType, ProjectBudgetStatus
from app.modules.projects.models.projects import REASON_MAX_LENGTH
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name
from app.shared.schemas.money import DecimalText, Money

MAX_LINES = 200

type BudgetAmount = Annotated[DecimalText, Field(gt=0, max_digits=15, decimal_places=4)]
type BudgetReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]


class ProjectBudgetLineInput(RequestSchema):
    cost_type: CostType
    description: Name | None = None
    amount: BudgetAmount = Field(description="In the organization's base currency")


type BudgetLines = Annotated[
    list[ProjectBudgetLineInput], Field(min_length=1, max_length=MAX_LINES)
]


class ProjectBudgetCreate(RequestSchema):
    reason: BudgetReason | None = Field(
        default=None, description="Why it changes. Required once a budget was approved"
    )
    lines: BudgetLines


class ProjectBudgetUpdate(UpdateSchema):
    """While it is a draft, or returned. `lines` replaces all of them."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"lines"})

    reason: BudgetReason | None = None
    lines: BudgetLines | None = None


class ProjectBudgetSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None, description="One of the organization's for budgets, if it has several"
    )


class ProjectBudgetWithdraw(ActionRequest):
    comment: BudgetReason | None = None


class ProjectBudgetLineRead(ResponseSchema):
    id: uuid.UUID
    cost_type: CostType
    description: str | None
    amount: Money


class CostTypeTotal(ResponseSchema):
    cost_type: CostType
    amount: Money


class ProjectBudgetRead(ResponseSchema):
    id: uuid.UUID
    project_id: uuid.UUID
    revision_no: int
    status: ProjectBudgetStatus
    reason: str | None
    total: Money
    by_type: list[CostTypeTotal]
    submitted_at: datetime | None
    approved_at: datetime | None
    version: int
    created_at: datetime


class ProjectBudgetDetail(ProjectBudgetRead):
    """One revision, as its page and its approvers read it."""

    project_number: str
    project_name: str
    lines: list[ProjectBudgetLineRead]
    approval: RecordApproval | None = Field(description="Its latest, whatever became of it")
    can_manage: bool = Field(description="Changing and sending it, until the project is over")


class ProjectBudgetStanding(ResponseSchema):
    """The budget against what was spent, in the organization's base currency. Nothing is counted
    twice: an order's price is committed until it comes, then received, and actual once the ledger
    has it. `committed`, `received`, and `remaining` are null while an exchange rate is missing."""

    approved: ProjectBudgetRead | None
    in_preparation: ProjectBudgetRead | None = Field(
        description="A draft, in review, or returned revision"
    )
    committed: Money | None = Field(description="Ordered and still to come")
    received: Money | None = Field(description="Came, and not posted to the ledger yet")
    actual: Money = Field(description="Posted to the ledger as the project's costs")
    remaining: Money | None = Field(description="Below zero once it is overspent")
    missing_rates: list[str] = Field(
        description="Currencies of its orders without an exchange rate today"
    )
    can_manage: bool
