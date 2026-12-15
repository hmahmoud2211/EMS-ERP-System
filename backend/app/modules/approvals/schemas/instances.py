"""Schemas for approval instances, tasks, and actions (ARCHITECTURE §10, D-089).

Amounts are `Money`: a decimal string with its currency (API_CONVENTIONS §10). People are named by
`UserSummary`, the account's display name and email.
"""

import uuid
from datetime import datetime

from pydantic import Field

from app.modules.approvals.enums import ActionType, InstanceStatus, TaskStatus
from app.modules.approvals.models import COMMENT_MAX_LENGTH
from app.modules.approvals.schemas.generic_requests import GenericRequestDetail
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.money import Money


class ActionRead(ResponseSchema):
    id: uuid.UUID
    action: ActionType
    workflow_task_id: uuid.UUID | None
    # None when the engine acted on its own, such as an escalation.
    actor: UserSummary | None
    # The assignee, when their delegate acted.
    on_behalf_of: UserSummary | None
    # Who a task was handed to.
    target: UserSummary | None
    comment: str | None
    occurred_at: datetime


class InstanceSummary(ResponseSchema):
    id: uuid.UUID
    workflow_definition_id: uuid.UUID
    workflow_name_en: str | None
    workflow_name_ar: str | None
    workflow_version_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    reference: str
    status: InstanceStatus
    requester: UserSummary | None
    prepared_by_user_id: uuid.UUID | None
    current_step_order: int | None
    # Whether its requester may withdraw it while it is in review, and not only once returned.
    cancellable_in_review: bool
    # The record's amount when it was submitted, for conditions and lists.
    amount: Money | None
    submitted_at: datetime
    completed_at: datetime | None


class TaskSummary(ResponseSchema):
    id: uuid.UUID
    status: TaskStatus
    workflow_step_id: uuid.UUID
    step_order: int
    step_name_en: str | None
    step_name_ar: str | None
    assignee: UserSummary | None
    delegated_from: UserSummary | None
    due_at: datetime | None
    acted_at: datetime | None
    escalated_at: datetime | None


class PendingCount(ResponseSchema):
    pending: int


class TaskListItem(TaskSummary):
    """A task in the inbox. `on_behalf_of` is the assignee when the caller acts for them through a
    delegation."""

    on_behalf_of: UserSummary | None
    instance: InstanceSummary


class TaskRead(TaskListItem):
    actions: list[ActionRead]
    # The request itself, when it is a generic request (D-090); a module shows its own records.
    generic_request: GenericRequestDetail | None


class InstanceRead(InstanceSummary):
    tasks: list[TaskSummary]
    actions: list[ActionRead]
    generic_request: GenericRequestDetail | None


class DecisionRequest(RequestSchema):
    """`approve` takes an optional comment."""

    comment: str | None = Field(default=None, min_length=1, max_length=COMMENT_MAX_LENGTH)


class ReasonRequest(RequestSchema):
    """`reject` and `return` need the reason, for the requester."""

    comment: str = Field(min_length=1, max_length=COMMENT_MAX_LENGTH)


class HandOverRequest(RequestSchema):
    """`delegate` (by the assignee) and `reassign` (by an administrator)."""

    user_id: uuid.UUID
    comment: str | None = Field(default=None, min_length=1, max_length=COMMENT_MAX_LENGTH)
