"""Public interface of `approvals`, the only part other modules may import (ARCHITECTURE §6.2).

A module that sends records for approval registers their entity type (`registry.approvals`, in
`app.shared.services.approvables`), then, in its own transaction:

- `submit`: starts the record's approval under a workflow's published version;
- `resubmit`: sends a returned record back into review, with its new snapshot;
- `cancel`: withdraws it, once returned, or in review where the workflow allows it;
- `current_approval`: the record's latest approval, for its detail page.

The engine calls the type's hook with every outcome in the same transaction, and the module
commits. Decisions are never made here: approvers use `/approval-tasks` (D-089).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import InstanceStatus
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.services.submissions import Submissions
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject

__all__ = ["ApprovalState", "InstanceStatus", "cancel", "current_approval", "resubmit", "submit"]


@dataclass(frozen=True)
class ApprovalState:
    workflow_instance_id: uuid.UUID
    status: InstanceStatus
    current_step_order: int | None
    submitted_at: datetime
    completed_at: datetime | None


def _state(instance: WorkflowInstance) -> ApprovalState:
    return ApprovalState(
        workflow_instance_id=instance.id,
        status=InstanceStatus(instance.status),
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


async def current_approval(
    session: AsyncSession, organization_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID
) -> ApprovalState | None:
    """The record's latest approval, whatever its status, or None if it never had one."""
    statement = (
        select(WorkflowInstance)
        .where(
            WorkflowInstance.organization_id == organization_id,
            WorkflowInstance.entity_type == entity_type,
            WorkflowInstance.entity_id == entity_id,
        )
        .order_by(WorkflowInstance.submitted_at.desc(), WorkflowInstance.id.desc())
        .limit(1)
    )
    instance = (await session.execute(statement)).scalar_one_or_none()
    return _state(instance) if instance is not None else None
