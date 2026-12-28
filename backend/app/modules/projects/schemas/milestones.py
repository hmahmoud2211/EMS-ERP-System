"""Schemas for the milestones of a project, beside what its contract bills (D-136, A10)."""

import uuid
from datetime import date
from typing import ClassVar

from pydantic import Field

from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name
from app.shared.schemas.money import Money


class ProjectMilestoneCreate(RequestSchema):
    name: Name
    due_on: Day
    contract_milestone_id: uuid.UUID | None = Field(
        default=None, description="The payment of the contract that waits for it, for one milestone"
    )


class ProjectMilestoneUpdate(UpdateSchema):
    """Until it is reached (`409 projects.milestone_reached`)."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "due_on"})

    name: Name | None = None
    due_on: Day | None = None
    contract_milestone_id: uuid.UUID | None = None


class ProjectMilestoneRead(ResponseSchema):
    id: uuid.UUID
    name: str
    due_on: date
    reached_on: date | None
    overdue: bool
    contract_milestone_id: uuid.UUID | None
    version: int


class ContractPayment(ResponseSchema):
    """A billing milestone of the contract."""

    id: uuid.UUID
    title: str
    due_on: date | None
    # Left out without `projects.costs.view`.
    amount: Money | None = None


class ProjectMilestones(ResponseSchema):
    """The project's, by the day they are due, and the contract's, in its order."""

    items: list[ProjectMilestoneRead]
    contract_payments: list[ContractPayment]
