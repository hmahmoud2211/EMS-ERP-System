"""Schemas for opportunities and the pipeline (D-122)."""

import uuid
from datetime import date, datetime
from typing import ClassVar

from pydantic import Field

from app.modules.crm.schemas.catalogs import CrmEntrySummary, Percent, StageSummary
from app.modules.crm.schemas.contacts import Comment, ContactSummary
from app.modules.crm.schemas.customers import CustomerSummary, Notes
from app.modules.crm.schemas.leads import EstimatedValue, LeadSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, Name
from app.shared.schemas.money import Money, PlainDecimal


class _Details(RequestSchema):
    contact_id: uuid.UUID | None = Field(default=None, description="One of the customer's")
    source_id: uuid.UUID | None = None
    estimated_value: EstimatedValue | None = None
    currency_code: CurrencyCode | None = None
    expected_close_on: Day | None = None
    description: Notes | None = None


class OpportunityCreate(_Details):
    title: Name
    customer_id: uuid.UUID
    stage_id: uuid.UUID | None = Field(
        default=None, description="An open one. By default the first of the pipeline"
    )
    probability: Percent | None = Field(default=None, description="By default the stage's")
    owner_user_id: uuid.UUID | None = Field(
        default=None, description="The sales representative. By default the caller"
    )


class OpportunityUpdate(_Details, UpdateSchema):
    """While it is open. Its stage changes by `actions/move`."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "probability", "owner_user_id"})

    title: Name | None = None
    probability: Percent | None = None
    owner_user_id: uuid.UUID | None = None


class OpportunityMove(ActionRequest):
    """To another stage: forward, back, to won or lost, or open again."""

    stage_id: uuid.UUID
    lost_reason_id: uuid.UUID | None = Field(
        default=None, description="Required to lose it, and only then"
    )
    note: Comment | None = None


class OpportunitySummary(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str


class OpportunityListItem(OpportunitySummary):
    customer: CustomerSummary
    stage: StageSummary
    probability: PlainDecimal
    value: Money | None
    expected_close_on: date | None
    owner: UserSummary | None
    closed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class OpportunityRead(OpportunityListItem):
    contact: ContactSummary | None
    source: CrmEntrySummary | None
    lead: LeadSummary | None
    lost_reason: CrmEntrySummary | None
    description: str | None
    # Whether the caller's permissions cover this one.
    can_update: bool
    can_delete: bool


class StageChangeRead(ResponseSchema):
    id: uuid.UUID
    from_stage: StageSummary | None
    to_stage: StageSummary
    note: str | None
    created_by: UserSummary | None
    created_at: datetime


class StageChangeList(ResponseSchema):
    items: list[StageChangeRead]


class PipelineTotals(ResponseSchema):
    count: int
    # One sum for each currency: amounts in different ones are never added up.
    values: list[Money]
    # The same, each value counted as far as it is probable.
    weighted: list[Money]


class StageTotals(PipelineTotals):
    stage: StageSummary


class PipelineSummary(ResponseSchema):
    """The pipeline's stages in their order, with what the caller sees in each."""

    stages: list[StageTotals]
    open: PipelineTotals = Field(description="Over the stages that are neither won nor lost")
