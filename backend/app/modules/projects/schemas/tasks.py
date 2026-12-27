"""Schemas for the tasks of projects (D-136)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.employees.interface import EmployeeSummary
from app.modules.projects.enums import ProjectPriority, ProjectTaskStatus
from app.modules.projects.models.planning import MAX_ASSIGNEES, MAX_DEPENDENCIES
from app.modules.projects.schemas.projects import ProjectDescription, ProjectReason
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Name

type Hours = Annotated[Decimal, Field(gt=0, max_digits=8, decimal_places=2)]
type Assignees = Annotated[list[uuid.UUID], Field(max_length=MAX_ASSIGNEES)]
type Dependencies = Annotated[list[uuid.UUID], Field(max_length=MAX_DEPENDENCIES)]


class ProjectTaskCreate(RequestSchema):
    title: Name
    description: ProjectDescription | None = None
    element_id: uuid.UUID | None = Field(
        default=None, description="The part of the work it belongs to. Not for a subtask"
    )
    parent_id: uuid.UUID | None = Field(
        default=None, description="The task it is a subtask of, which is no subtask itself"
    )
    priority: ProjectPriority = ProjectPriority.NORMAL
    starts_on: Day | None = None
    due_on: Day | None = None
    planned_hours: Hours | None = None
    assignee_ids: Assignees = Field(default=[], description="Members of the project")
    depends_on_ids: Dependencies = Field(
        default=[], description="Tasks of the project that are finished before it starts"
    )


class ProjectTaskUpdate(UpdateSchema):
    """While it is neither done nor cancelled (`409 projects.task_finished`). The assignees and the
    dependencies replace those it has."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"title", "priority", "assignee_ids", "depends_on_ids"}
    )

    title: Name | None = None
    description: ProjectDescription | None = None
    element_id: uuid.UUID | None = None
    priority: ProjectPriority | None = None
    starts_on: Day | None = None
    due_on: Day | None = None
    planned_hours: Hours | None = None
    assignee_ids: Assignees | None = None
    depends_on_ids: Dependencies | None = None


class ProjectTaskStop(ActionRequest):
    """What is in its way, or why it is cancelled."""

    reason: ProjectReason


class TaskProject(ResponseSchema):
    id: uuid.UUID
    number: str
    name: str


class ProjectTaskSummary(ResponseSchema):
    id: uuid.UUID
    task_no: int
    title: str
    status: ProjectTaskStatus


class ProjectTaskListItem(ProjectTaskSummary):
    project: TaskProject
    element_id: uuid.UUID | None
    parent_id: uuid.UUID | None
    priority: ProjectPriority
    starts_on: date | None
    due_on: date | None
    overdue: bool
    planned_hours: Decimal | None
    assignees: list[EmployeeSummary]
    depends_on_ids: list[uuid.UUID]
    version: int
    updated_at: datetime


class ProjectTaskRead(ProjectTaskListItem):
    description: str | None
    started_on: date | None
    completed_on: date | None
    status_reason: str | None
    depends_on: list[ProjectTaskSummary]
    needed_by: list[ProjectTaskSummary] = Field(description="Those that depend on it")
    subtasks: list[ProjectTaskSummary]
    can_manage: bool
    can_work: bool = Field(description="Start, block, complete, or reopen it")
    created_at: datetime
