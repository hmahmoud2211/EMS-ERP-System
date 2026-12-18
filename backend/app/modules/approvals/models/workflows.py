"""The approval engine's tables (DATABASE_SCHEMA §9, ARCHITECTURE §10, D-089).

- `workflow_definitions`: one workflow of an organization for one entity type.
- `workflow_versions`: its versions. A draft is edited; publishing freezes it, and an instance stays
  pinned to the version it started under.
- `workflow_steps`: a version's steps. Steps that share `step_order` form one stage and run side by
  side; the stage completes by its `parallel_mode`.
- `workflow_instances`: one record's approval, with the snapshot its conditions test.
- `workflow_tasks`: one approver's task in a step. A task without an assignee waits for an
  administrator to assign it: its step found nobody who could approve.
- `workflow_actions`: every action, append-only: who acted, on whose behalf, and why.
- `approval_delegations`: a user's standing delegation of their tasks to another user.

An instance and a delegation may name a request type (`requests.py`): a delegation limited to one
covers only the tasks of its requests (D-090).

Links between them are composite foreign keys on `(organization_id, <id>)`, so nothing points into
another organization. Every change is in the audit trail.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.approvals.enums import (
    ActionType,
    EscalationAction,
    InstanceStatus,
    ParallelMode,
    TaskStatus,
    VersionStatus,
)
from app.modules.approvals.models.columns import (
    CODE_PATTERN,
    COMMENT_MAX_LENGTH,
    REFERENCE_MAX_LENGTH,
    SLA_HOURS_RANGE,
    STEP_ORDER_RANGE,
)
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.reference import Currency
from app.shared.models.tenant import TenantMixin
from app.shared.services.approvables import ENTITY_TYPE_PATTERN

_OPEN = "status IN ('in_review', 'returned')"


class WorkflowDefinition(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "workflow_definitions"
    __audit__ = AuditPolicy("approvals.workflow_definition")

    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # A type a module registered (`registry.approvals`): what the workflow routes.
    entity_type: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(server_default=true())
    # Whether a requester may withdraw a record while it is in review, not only once returned.
    cancellable_in_review: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "entity_type"),
        CheckConstraint(f"code ~ '{CODE_PATTERN}'", name="code_format"),
        CheckConstraint(f"entity_type ~ '{ENTITY_TYPE_PATTERN}'", name="entity_type_format"),
        any_present("name_present", "name_en", "name_ar"),
    )


class WorkflowVersion(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "workflow_versions"
    __audit__ = AuditPolicy("approvals.workflow_version")

    workflow_definition_id: Mapped[uuid.UUID]
    version_no: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))
    published_at: Mapped[datetime | None]
    published_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))

    __table_args__ = (
        same_organization("workflow_definition_id", "workflow_definitions"),
        UniqueConstraint("workflow_definition_id", "version_no"),
        UniqueConstraint("organization_id", "id"),
        # At most one draft and one published version per workflow.
        Index(
            "uq_workflow_versions_draft",
            "workflow_definition_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_workflow_versions_published",
            "workflow_definition_id",
            unique=True,
            postgresql_where=text("status = 'published'"),
        ),
        Index(None, "organization_id", "workflow_definition_id"),
        CheckConstraint("version_no >= 1", name="version_no_positive"),
        CheckConstraint("(status = 'draft') = (published_at IS NULL)", name="published_at_matches"),
        enum_check("status", VersionStatus),
    )


class WorkflowStep(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "workflow_steps"
    __audit__ = AuditPolicy("approvals.workflow_step")

    workflow_version_id: Mapped[uuid.UUID]
    step_order: Mapped[int] = mapped_column(SmallInteger)
    parallel_mode: Mapped[str] = mapped_column(String(10))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # A registered resolver (`registry.approvals.resolvers`), and its validated configuration.
    resolver_type: Mapped[str] = mapped_column(String(100))
    resolver_config: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    # A declarative predicate over the entity type's facts (D-089); null applies always.
    condition: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    sla_hours: Mapped[int | None]
    escalation_action: Mapped[str] = mapped_column(String(30))

    __table_args__ = (
        same_organization("workflow_version_id", "workflow_versions"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "workflow_version_id", "step_order"),
        between("step_order", STEP_ORDER_RANGE),
        between("sla_hours", SLA_HOURS_RANGE),
        CheckConstraint(
            "escalation_action = 'none' OR sla_hours IS NOT NULL", name="escalation_needs_sla"
        ),
        enum_check("parallel_mode", ParallelMode),
        enum_check("escalation_action", EscalationAction),
        any_present("name_present", "name_en", "name_ar"),
    )


class WorkflowInstance(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "workflow_instances"
    # The facts copy values of the record, whose own trail records them as its module decides,
    # such as a quotation's margin, which it never records (D-126).
    __audit__ = AuditPolicy("approvals.workflow_instance", redacted=frozenset({"facts"}))

    workflow_version_id: Mapped[uuid.UUID]
    entity_type: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[uuid.UUID]
    # What approvers see to identify the record, such as its number.
    reference: Mapped[str] = mapped_column(String(REFERENCE_MAX_LENGTH))
    requester_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    prepared_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    status: Mapped[str] = mapped_column(String(20))
    # The stage in review; null once the instance is no longer in review.
    current_step_order: Mapped[int | None] = mapped_column(SmallInteger)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    currency_code: Mapped[str | None] = mapped_column(CHAR(3), ForeignKey(Currency.code))
    # The entity type's declared facts as submitted, for the conditions.
    facts: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    # The request type it was raised as, if any: delegations may be limited to one (D-090).
    request_type_id: Mapped[uuid.UUID | None]
    submitted_at: Mapped[datetime] = mapped_column(server_default=func.now())
    completed_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("workflow_version_id", "workflow_versions"),
        same_organization("request_type_id", "request_types"),
        UniqueConstraint("organization_id", "id"),
        # One approval in progress per record.
        Index(
            "uq_workflow_instances_active",
            "entity_type",
            "entity_id",
            unique=True,
            postgresql_where=text(_OPEN),
        ),
        Index(None, "organization_id", "requester_user_id"),
        Index(None, "organization_id", "entity_type", "entity_id"),
        Index(None, "organization_id", "workflow_version_id"),
        CheckConstraint("(amount IS NULL) = (currency_code IS NULL)", name="amount_has_currency"),
        CheckConstraint(
            f"(NOT ({_OPEN})) = (completed_at IS NOT NULL)", name="completed_at_matches"
        ),
        CheckConstraint(
            "status = 'in_review' OR current_step_order IS NULL", name="step_only_in_review"
        ),
        enum_check("status", InstanceStatus),
    )


class WorkflowTask(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "workflow_tasks"
    __audit__ = AuditPolicy("approvals.workflow_task")

    workflow_instance_id: Mapped[uuid.UUID]
    workflow_step_id: Mapped[uuid.UUID]
    # Null while nobody could be found: an administrator assigns it (D-089).
    assignee_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    # The previous assignee, after a delegation, a reassignment, or an escalation.
    delegated_from_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    status: Mapped[str] = mapped_column(String(20))
    due_at: Mapped[datetime | None]
    # When it stopped being pending, whatever closed it.
    acted_at: Mapped[datetime | None]
    # A task escalates once.
    escalated_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("workflow_instance_id", "workflow_instances"),
        same_organization("workflow_step_id", "workflow_steps"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "workflow_instance_id"),
        Index(None, "assignee_user_id", "status"),
        Index(
            "ix_workflow_tasks_overdue",
            "due_at",
            postgresql_where=text("status = 'pending' AND escalated_at IS NULL"),
        ),
        CheckConstraint("(status = 'pending') = (acted_at IS NULL)", name="acted_at_matches"),
        enum_check("status", TaskStatus),
    )


class WorkflowAction(UuidPrimaryKeyMixin, TenantMixin, Base):
    """Append-only: an action is never changed or deleted."""

    __tablename__ = "workflow_actions"
    __audit__ = AuditPolicy("approvals.workflow_action")

    workflow_instance_id: Mapped[uuid.UUID]
    workflow_task_id: Mapped[uuid.UUID | None]
    # Null for the engine's own actions, such as an escalation.
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    # The assignee a delegate acted for.
    on_behalf_of_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    # Who a delegation, reassignment, or escalation handed the task to.
    target_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    action: Mapped[str] = mapped_column(String(20))
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        same_organization("workflow_instance_id", "workflow_instances"),
        same_organization("workflow_task_id", "workflow_tasks"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "workflow_instance_id", "occurred_at"),
        CheckConstraint(f"char_length(comment) <= {COMMENT_MAX_LENGTH}", name="comment_length"),
        enum_check("action", ActionType),
    )


class ApprovalDelegation(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """While it runs, the delegate may act on the delegator's tasks, on their behalf."""

    __tablename__ = "approval_delegations"
    __audit__ = AuditPolicy("approvals.delegation")

    delegator_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    delegate_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
    # Null covers every task; otherwise only those of this request type's requests (D-090).
    request_type_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("request_type_id", "request_types"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "delegate_user_id"),
        Index(None, "organization_id", "delegator_user_id"),
        CheckConstraint("delegator_user_id <> delegate_user_id", name="not_self"),
        CheckConstraint("ends_at > starts_at", name="ends_after_start"),
    )
