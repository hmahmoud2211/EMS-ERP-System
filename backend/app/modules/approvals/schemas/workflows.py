"""Schemas for workflow definitions, versions, and steps (ARCHITECTURE §10, D-089)."""

import uuid
from datetime import datetime
from typing import Any, ClassVar

from pydantic import Field

from app.modules.access.interface import RoleSummary
from app.modules.approvals.enums import EscalationAction, ParallelMode, VersionStatus
from app.modules.approvals.models import CODE_PATTERN, SLA_HOURS_RANGE, STEP_ORDER_RANGE
from app.modules.approvals.schemas.conditions import Condition
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name
from app.shared.services.approvables import ENTITY_TYPE_PATTERN, FactKind

MAX_STEPS = 30


class WorkflowDefinitionCreate(RequestSchema):
    """At least one name is required. Creating a workflow also creates its first draft."""

    code: str = Field(pattern=CODE_PATTERN, examples=["purchase_request"])
    name_en: Name | None = None
    name_ar: Name | None = None
    entity_type: str = Field(pattern=ENTITY_TYPE_PATTERN, examples=["approvals.generic_request"])
    cancellable_in_review: bool = False


class WorkflowDefinitionUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"active", "cancellable_in_review"})

    name_en: Name | None = None
    name_ar: Name | None = None
    active: bool | None = None
    cancellable_in_review: bool | None = None


class WorkflowDefinitionRead(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    entity_type: str
    active: bool
    cancellable_in_review: bool
    version: int
    created_at: datetime
    updated_at: datetime


class StepWrite(RequestSchema):
    """Steps that share `step_order` run side by side, and must agree on `parallel_mode`."""

    step_order: int = Field(ge=STEP_ORDER_RANGE[0], le=STEP_ORDER_RANGE[1])
    parallel_mode: ParallelMode = ParallelMode.ALL
    name_en: Name | None = None
    name_ar: Name | None = None
    resolver_type: str = Field(max_length=100, examples=["direct_manager"])
    resolver_config: dict[str, Any] = Field(default_factory=dict, examples=[{}])
    condition: Condition | None = None
    sla_hours: int | None = Field(default=None, ge=SLA_HOURS_RANGE[0], le=SLA_HOURS_RANGE[1])
    escalation_action: EscalationAction = EscalationAction.NONE


class StepsReplace(RequestSchema):
    steps: list[StepWrite] = Field(max_length=MAX_STEPS)


class VersionPublish(RequestSchema):
    # Somebody said that nobody has to approve: without it, a version without steps is a mistake.
    without_approval: bool = False


class StepRead(ResponseSchema):
    id: uuid.UUID
    step_order: int
    parallel_mode: ParallelMode
    name_en: str | None
    name_ar: str | None
    resolver_type: str
    resolver_config: dict[str, Any]
    # Who a `specific_user` step names.
    approver: UserSummary | None = None
    condition: dict[str, Any] | None
    sla_hours: int | None
    escalation_action: EscalationAction


class WorkflowVersionListItem(ResponseSchema):
    id: uuid.UUID
    workflow_definition_id: uuid.UUID
    version_no: int
    status: VersionStatus
    published_at: datetime | None
    published_by_id: uuid.UUID | None
    created_at: datetime


class WorkflowVersionRead(WorkflowVersionListItem):
    steps: list[StepRead]


class ResolverRead(ResponseSchema):
    """A resolver a step may use, with the JSON Schema of its configuration."""

    code: str
    config_schema: dict[str, Any]


class FactRead(ResponseSchema):
    name: str
    kind: FactKind
    choices: list[str]


class ApprovableTypeRead(ResponseSchema):
    """An entity type a workflow may route, with the facts its conditions may test."""

    entity_type: str
    facts: list[FactRead]


class ApprovalCatalog(ResponseSchema):
    """What a workflow may use: the installed modules' entity types and resolvers, and the
    organization's roles."""

    entity_types: list[ApprovableTypeRead]
    resolvers: list[ResolverRead]
    # For a `role_in_scope` step.
    roles: list[RoleSummary]
