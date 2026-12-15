"""What an engine step writes beside the instance and its tasks (D-089).

The action trail, the owning module's hook, and the outbox events, all in the caller's
transaction. `Engine` builds on it; the services that act outside a stage use it through theirs.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import ActionType, InstanceStatus
from app.modules.approvals.events import (
    INSTANCE_EVENTS,
    TASK_ASSIGNED,
    InstanceChanged,
    TaskAssigned,
)
from app.modules.approvals.models import WorkflowAction, WorkflowInstance, WorkflowTask
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalOutcome, Outcome
from app.shared.services.outbox import emit


class Effects:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, now: datetime | None = None
    ) -> None:
        self.session = session
        self.registry = registry
        self.now = now or datetime.now(UTC)

    def record(
        self,
        instance: WorkflowInstance,
        action: ActionType,
        actor: uuid.UUID | None,
        *,
        task: WorkflowTask | None = None,
        on_behalf_of: uuid.UUID | None = None,
        target: uuid.UUID | None = None,
        comment: str | None = None,
    ) -> None:
        self.session.add(
            WorkflowAction(
                id=uuid.uuid7(),
                organization_id=instance.organization_id,
                workflow_instance_id=instance.id,
                workflow_task_id=task.id if task is not None else None,
                actor_user_id=actor,
                on_behalf_of_user_id=on_behalf_of,
                target_user_id=target,
                action=action,
                comment=comment,
            )
        )

    async def hook(
        self,
        instance: WorkflowInstance,
        outcome: Outcome,
        actor: uuid.UUID | None,
        comment: str | None,
    ) -> None:
        approvable = self.registry.approvals.types[instance.entity_type]
        result = ApprovalOutcome(
            outcome=outcome,
            entity_type=instance.entity_type,
            entity_id=instance.entity_id,
            organization_id=instance.organization_id,
            workflow_instance_id=instance.id,
            actor_user_id=actor,
            comment=comment,
        )
        await approvable.hook(self.session, result)

    async def announce(
        self, instance: WorkflowInstance, task: WorkflowTask, assignee: uuid.UUID
    ) -> None:
        payload = TaskAssigned(
            workflow_task_id=task.id, workflow_instance_id=instance.id, assignee_user_id=assignee
        )
        await emit(
            self.session,
            TASK_ASSIGNED,
            payload,
            aggregate_id=task.id,
            organization_id=instance.organization_id,
        )

    async def publish(self, instance: WorkflowInstance, status: InstanceStatus) -> None:
        payload = InstanceChanged(
            workflow_instance_id=instance.id,
            entity_type=instance.entity_type,
            entity_id=instance.entity_id,
            requester_user_id=instance.requester_user_id,
            status=status,
        )
        await emit(
            self.session,
            INSTANCE_EVENTS[status],
            payload,
            aggregate_id=instance.id,
            organization_id=instance.organization_id,
        )
