"""Schemas for a contract's billing milestones (D-130). They change while the contract may; an
accepted variation adds or reduces them (G7)."""

import uuid
from datetime import date
from typing import ClassVar

from pydantic import Field

from app.modules.contracts.schemas.common import Amount
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name
from app.shared.schemas.money import PlainDecimal


class MilestoneCreate(RequestSchema):
    """Added after the others."""

    title: Name
    amount: Amount = Field(description="In the contract's currency, before tax")
    due_on: Day | None = Field(default=None, description="None: billed on an event")


class MilestoneUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "amount"})

    title: Name | None = None
    amount: Amount | None = None
    due_on: Day | None = None


class MilestoneRead(ResponseSchema):
    id: uuid.UUID
    position: int
    title: str
    amount: PlainDecimal
    percent: PlainDecimal = Field(description="Of the contract's value")
    due_on: date | None
    variation_id: uuid.UUID | None = Field(description="The accepted variation that added it")
    version: int
