"""The plan of a project: its work breakdown structure, and its tasks with whom they are given to
and what they depend on (DATABASE_SCHEMA §18, D-136)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.projects.enums import ProjectPriority, ProjectTaskStatus
from app.modules.projects.models.projects import (
    DESCRIPTION_MAX_LENGTH,
    NAME_MAX_LENGTH,
    REASON_MAX_LENGTH,
)
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

PROJECT_TASK: Final = "projects.task"

MAX_ELEMENTS: Final = 500
MAX_DEPTH: Final = 6
MAX_TASKS: Final = 2000
MAX_ASSIGNEES: Final = 20
MAX_DEPENDENCIES: Final = 50


class WbsElement(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A part of the project's work. Its code, such as 1.2.1, follows from where it stands."""

    __tablename__ = "wbs_elements"
    __audit__ = AuditPolicy("projects.wbs_element")

    project_id: Mapped[uuid.UUID]
    parent_id: Mapped[uuid.UUID | None]
    # Among those under the same parent, from 1.
    position: Mapped[int] = mapped_column(SmallInteger)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))

    __table_args__ = (
        same_organization("project_id", "projects", ondelete="CASCADE"),
        same_organization("parent_id", "wbs_elements"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "project_id"),
        Index(None, "organization_id", "parent_id"),
        CheckConstraint("position > 0", name="position_positive"),
    )


class ProjectTask(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Work to do. A subtask belongs to a task, which has no parent itself, and stands in the
    structure where that task does."""

    __tablename__ = "project_tasks"
    __audit__ = AuditPolicy(PROJECT_TASK)

    project_id: Mapped[uuid.UUID]
    # Within the project, from 1.
    task_no: Mapped[int] = mapped_column(Integer)
    element_id: Mapped[uuid.UUID | None]
    parent_id: Mapped[uuid.UUID | None]
    title: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), server_default=ProjectPriority.NORMAL.value)
    # As planned. The actual hours come from timesheets (P5-06).
    starts_on: Mapped[date | None]
    due_on: Mapped[date | None]
    planned_hours: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    status: Mapped[str] = mapped_column(String(20), server_default=ProjectTaskStatus.TODO.value)
    # As it happened.
    started_on: Mapped[date | None]
    completed_on: Mapped[date | None]
    # What is in its way, or why it was cancelled.
    status_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))

    __table_args__ = (
        same_organization("project_id", "projects", ondelete="CASCADE"),
        same_organization("element_id", "wbs_elements"),
        same_organization("parent_id", "project_tasks"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "project_id", "task_no"),
        Index(None, "organization_id", "element_id"),
        Index(None, "organization_id", "parent_id"),
        Index(None, "organization_id", "status", "due_on"),
        enum_check("status", ProjectTaskStatus),
        enum_check("priority", ProjectPriority),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
        CheckConstraint("parent_id IS NULL OR element_id IS NULL", name="subtask_has_no_element"),
        CheckConstraint("parent_id <> id", name="not_its_own_parent"),
        CheckConstraint("starts_on <= due_on", name="starts_before_it_is_due"),
        CheckConstraint("planned_hours > 0", name="planned_hours_positive"),
        CheckConstraint(
            "status NOT IN ('in_progress', 'blocked', 'done') OR started_on IS NOT NULL",
            name="started_has_day",
        ),
        CheckConstraint("(status = 'done') = (completed_on IS NOT NULL)", name="done_has_day"),
        CheckConstraint(
            "(status IN ('blocked', 'cancelled')) = (status_reason IS NOT NULL)",
            name="stopped_has_reason",
        ),
    )


class TaskAssignee(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """A member of the project whom the task is given to."""

    __tablename__ = "task_assignees"
    __audit__ = AuditPolicy("projects.task_assignee")

    task_id: Mapped[uuid.UUID]
    employee_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("task_id", "project_tasks", ondelete="CASCADE"),
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "task_id", "employee_id"),
        Index(None, "organization_id", "employee_id"),
    )


class TaskDependency(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """The task starts once the other is finished. Never in a loop, which the service checks."""

    __tablename__ = "task_dependencies"
    __audit__ = AuditPolicy("projects.task_dependency")

    task_id: Mapped[uuid.UUID]
    depends_on_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("task_id", "project_tasks", ondelete="CASCADE"),
        same_organization(
            "depends_on_id",
            "project_tasks",
            # With the project's whole plan. Alone, a task that others need stays (the service).
            ondelete="CASCADE",
            name="fk_task_dependencies_depends_on_id_project_tasks",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "task_id", "depends_on_id"),
        Index(None, "organization_id", "depends_on_id"),
        CheckConstraint("task_id <> depends_on_id", name="not_itself"),
    )
