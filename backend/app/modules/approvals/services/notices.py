"""What the module's events tell whom (ARCHITECTURE §15, D-091). `notifications` records it.

- A pending task tells its assignee, and whoever may act on it through a running delegation.
- An overdue task tells the same people; an overdue task that nobody could be given tells the
  workflow administrators, who assign it.
- A decision tells the requester, unless nobody had to make one: they saw it as they asked.

Dispatch runs a little after the change, so a notice that is out of date by then, such as a task
decided or handed over meanwhile, tells nobody. The texts show the record's reference, in the app
only.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import permission_holders
from app.modules.approvals.enums import InstanceStatus, TaskStatus
from app.modules.approvals.events import (
    INSTANCE_EVENTS,
    TASK_ASSIGNED,
    TASK_OVERDUE,
    InstanceChanged,
    TaskAssigned,
    TaskOverdue,
)
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.permissions import WORKFLOWS_MANAGE
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.services.routing import excluded
from app.shared.services.approvables import ApprovalRegistry
from app.shared.services.notification_types import (
    Describe,
    NotificationMessage,
    NotificationType,
    Priority,
)
from app.shared.services.outbox import Event

TASK_ENTITY: Final = "approvals.workflow_task"


async def _pending(
    session: AsyncSession, event: Event[TaskAssigned] | Event[TaskOverdue]
) -> tuple[InstanceRepository, WorkflowInstance] | None:
    """The instance of the event's task, if the task still waits for the same person."""
    if event.organization_id is None:
        return None
    repository = InstanceRepository(session, event.organization_id)
    task = await repository.task(event.payload.workflow_task_id)
    if task is None or task.status != TaskStatus.PENDING:
        return None
    if task.assignee_user_id != event.payload.assignee_user_id:
        return None
    instance = await repository.instance(task.workflow_instance_id)
    return (repository, instance) if instance is not None else None


async def _tell_approvers(
    session: AsyncSession, event: Event[TaskAssigned] | Event[TaskOverdue]
) -> NotificationMessage | None:
    found = await _pending(session, event)
    assignee = event.payload.assignee_user_id
    if found is None or assignee is None:
        return None
    repository, instance = found
    now = datetime.now(UTC)
    delegates = await repository.delegates_of(assignee, now, instance.request_type_id)
    return _task_message(event, instance, {assignee, *delegates} - excluded(instance))


async def _tell_administrators(
    session: AsyncSession, event: Event[TaskOverdue]
) -> NotificationMessage | None:
    if event.payload.assignee_user_id is not None:
        return None
    found = await _pending(session, event)
    if found is None:
        return None
    _, instance = found
    holders = await permission_holders(session, instance.organization_id, WORKFLOWS_MANAGE)
    return _task_message(event, instance, set(holders))


def _task_message(
    event: Event[TaskAssigned] | Event[TaskOverdue],
    instance: WorkflowInstance,
    recipients: set[uuid.UUID],
) -> NotificationMessage:
    return NotificationMessage(
        recipient_user_ids=frozenset(recipients),
        entity_type=TASK_ENTITY,
        entity_id=event.payload.workflow_task_id,
        params={"reference": instance.reference},
    )


def _tell_requester(types: ApprovalRegistry) -> Describe[InstanceChanged]:
    async def describe(
        session: AsyncSession, event: Event[InstanceChanged]
    ) -> NotificationMessage | None:
        if event.organization_id is None:
            return None
        repository = InstanceRepository(session, event.organization_id)
        instance = await repository.instance(event.payload.workflow_instance_id)
        if instance is None or instance.status != event.payload.status:
            return None
        if instance.completed_at == instance.submitted_at:
            return None
        approvable = types.types.get(instance.entity_type)
        return NotificationMessage(
            recipient_user_ids=frozenset({instance.requester_user_id}),
            entity_type=instance.entity_type,
            entity_id=instance.entity_id,
            link=approvable.link if approvable is not None else None,
            params={"reference": instance.reference},
        )

    return describe


def notification_types(types: ApprovalRegistry) -> tuple[NotificationType[Any], ...]:
    tell_requester = _tell_requester(types)
    return (
        NotificationType(
            "approvals.task_assigned", TASK_ASSIGNED, _tell_approvers, link="/requests/tasks/{id}"
        ),
        NotificationType(
            "approvals.task_overdue",
            TASK_OVERDUE,
            _tell_approvers,
            link="/requests/tasks/{id}",
            priority=Priority.HIGH,
        ),
        NotificationType(
            "approvals.task_unassigned",
            TASK_OVERDUE,
            _tell_administrators,
            link="/requests/unassigned",
            priority=Priority.HIGH,
        ),
        *(
            NotificationType(
                f"approvals.request_{status.value}", INSTANCE_EVENTS[status], tell_requester
            )
            for status in (
                InstanceStatus.APPROVED,
                InstanceStatus.REJECTED,
                InstanceStatus.RETURNED,
            )
        ),
    )
