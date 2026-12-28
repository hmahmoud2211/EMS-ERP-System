"""Schemas for projects (D-135, D-138, BUSINESS_WORKFLOWS A8 and §9)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.crm.interface import CustomerSummary
from app.modules.organizations.interface import BranchSummary, DepartmentSummary
from app.modules.projects.enums import ProjectPriority, ProjectStatus
from app.modules.projects.models.projects import DESCRIPTION_MAX_LENGTH, REASON_MAX_LENGTH
from app.modules.projects.schemas.categories import ProjectCategorySummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Address, Day, Name
from app.shared.schemas.money import Money

type ProjectDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
type ProjectReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]


class ProjectCreate(RequestSchema):
    """From a contract that is signed and running, once (`409 projects.contract_has_project`), or
    without one, such as internal work."""

    contract_id: uuid.UUID | None = None
    customer_id: uuid.UUID | None = Field(
        default=None,
        description="Only without a contract, and then optional: a contract says whose it is",
    )
    category_id: uuid.UUID
    department_id: uuid.UUID
    branch_id: uuid.UUID | None = Field(
        default=None, description="By default the department's, if it is limited to one"
    )
    name: Name | None = Field(
        default=None, description="By default the contract's title: required without one"
    )
    description: ProjectDescription | None = None
    manager_user_id: uuid.UUID | None = Field(default=None, description="By default the caller")
    location: Address | None = None
    priority: ProjectPriority = ProjectPriority.NORMAL
    starts_on: Day | None = Field(default=None, description="By default the contract's")
    due_on: Day | None = Field(default=None, description="By default the contract's end")


class ProjectUpdate(UpdateSchema):
    """While it isn't closed or cancelled (`409 projects.project_over`)."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {
            "name",
            "category_id",
            "department_id",
            "manager_user_id",
            "priority",
        }
    )

    name: Name | None = None
    description: ProjectDescription | None = None
    category_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    manager_user_id: uuid.UUID | None = None
    location: Address | None = None
    priority: ProjectPriority | None = None
    starts_on: Day | None = None
    due_on: Day | None = None


class ProjectOnDay(ActionRequest):
    """By default today; not in the future, nor before what it follows."""

    on: Day | None = None


class ProjectHold(ActionRequest):
    reason: ProjectReason


class ProjectCancel(ProjectOnDay):
    reason: ProjectReason


class ProjectListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    name: str
    status: ProjectStatus
    priority: ProjectPriority
    completion_percent: int = Field(
        description="The share of its tasks that are done, rounded down, or 100 once completed"
    )
    customer: CustomerSummary | None
    category: ProjectCategorySummary
    manager: UserSummary | None
    starts_on: date | None
    due_on: date | None
    overdue: bool = Field(description="Unfinished after its planned completion")
    version: int
    created_at: datetime
    updated_at: datetime


class ProjectContract(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str


class ProjectRead(ProjectListItem):
    description: str | None
    contract: ProjectContract | None
    department: DepartmentSummary
    branch: BranchSummary | None
    location: str | None
    started_on: date | None
    completed_on: date | None
    closed_on: date | None
    cancelled_on: date | None
    status_reason: str | None
    member_count: int
    # Left out without `projects.costs.view`.
    contract_value: Money | None = Field(
        default=None,
        description="Before tax, with the contract's amendments so far. Null without one",
    )
    can_update: bool
    can_delete: bool
    can_manage_members: bool
    can_plan: bool
    can_see_budget: bool
    can_see_costs: bool


COST_FIELDS: frozenset[str] = frozenset({"contract_value"})
