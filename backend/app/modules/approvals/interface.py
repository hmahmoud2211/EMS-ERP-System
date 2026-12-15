"""Public interface of `approvals`, the only part other modules may import (ARCHITECTURE §6.2).

A module that sends records for approval registers their entity type (`registry.approvals`, in
`app.shared.services.approvables`), then, in its own transaction:

- `submit`: starts the record's approval under a workflow's published version;
- `resubmit`: sends a returned record back into review, with its new snapshot;
- `cancel`: withdraws it, once returned, or in review where the workflow allows it;
- `lock_approval`: locks the record's approval in progress, before the module locks the record;
- `current_approval`: the record's latest approval, for its detail page;
- `available_types`: the request types the organization raises such a record as, each with its
  workflow;
- `reviews`: whether a user is one of the record's approvers now, who must be able to read it.

The engine calls the type's hook with every outcome in the same transaction, and the module
commits. Decisions are never made here: approvers use `/approval-tasks` (D-089).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import InstanceStatus
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.services.submissions import Submissions
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject

__all__ = [
    "ApprovalState",
    "AvailableType",
    "InstanceStatus",
    "available_types",
    "cancel",
    "current_approval",
    "lock_approval",
    "resubmit",
    "reviews",
    "submit",
]


@dataclass(frozen=True)
class ApprovalState:
    workflow_instance_id: uuid.UUID
    status: InstanceStatus
    requester_user_id: uuid.UUID
    request_type_id: uuid.UUID | None
    current_step_order: int | None
    submitted_at: datetime
    completed_at: datetime | None


def _state(instance: WorkflowInstance) -> ApprovalState:
    return ApprovalState(
        workflow_instance_id=instance.id,
        status=InstanceStatus(instance.status),
        requester_user_id=instance.requester_user_id,
        request_type_id=instance.request_type_id,
        current_step_order=instance.current_step_order,
        submitted_at=instance.submitted_at,
        completed_at=instance.completed_at,
    )


async def submit(
    session: AsyncSession,
    registry: ModuleRegistry,
    subject: ApprovalSubject,
    workflow_definition_id: uuid.UUID,
) -> ApprovalState:
    """`409 approvals.already_submitted` if the record is already in review or returned, and
    `409 approvals.workflow_unavailable` for an inactive or unpublished workflow."""
    return _state(await Submissions(session, registry).submit(subject, workflow_definition_id))


async def resubmit(
    session: AsyncSession, registry: ModuleRegistry, subject: ApprovalSubject, actor: uuid.UUID
) -> ApprovalState:
    """`409 invalid_state_transition` unless the record was returned."""
    return _state(await Submissions(session, registry).resubmit(subject, actor))


async def cancel(
    session: AsyncSession,
    registry: ModuleRegistry,
    subject: ApprovalSubject,
    actor: uuid.UUID,
    comment: str | None = None,
) -> ApprovalState:
    """`409 approvals.cancel_in_review_forbidden` while in review, unless the workflow allows it."""
    submissions = Submissions(session, registry)
    instance = await submissions.cancel(
        subject.entity_type, subject.entity_id, subject.organization_id, actor, comment
    )
    return _state(instance)


async def lock_approval(
    session: AsyncSession, organization_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID
) -> None:
    """An approver's decision locks the approval first, then, through the hook, the record. A
    module that changes a record in review or returned locks in the same order."""
    await InstanceRepository(session, organization_id).open_for(entity_type, entity_id, lock=True)


async def current_approval(
    session: AsyncSession, organization_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID
) -> ApprovalState | None:
    """The record's latest approval, whatever its status, or None if it never had one."""
    repository = InstanceRepository(session, organization_id)
    instance = await repository.latest_for(entity_type, entity_id)
    return _state(instance) if instance is not None else None


@dataclass(frozen=True)
class AvailableType:
    id: uuid.UUID
    workflow_definition_id: uuid.UUID


async def available_types(
    session: AsyncSession, organization_id: uuid.UUID, entity_type: str
) -> list[AvailableType]:
    """The active request types of the entity type that have a published workflow, in display
    order."""
    available = await RequestRepository(session, organization_id).available()
    return [
        AvailableType(request_type.id, request_type.workflow_definition_id)
        for request_type, _ in available
        if request_type.entity_type == entity_type
    ]


async def reviews(
    session: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    entity_type: str,
    entity_id: uuid.UUID,
) -> bool:
    """Whether the user has, or decided, a task of the record's approval in progress, their own or
    one delegated to them now."""
    repository = InstanceRepository(session, organization_id)
    return await repository.reviews(user_id, entity_type, entity_id, datetime.now(UTC))
