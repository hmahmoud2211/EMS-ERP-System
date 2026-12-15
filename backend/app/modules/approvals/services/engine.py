"""The approval engine: how an instance moves through its pinned version (ARCHITECTURE §10, D-089).

Every method works on one instance whose row, and every one of its tasks, the caller has locked
(`tasks`, which new tasks are appended to). It records each action, calls the owning module's hook,
and emits the outbox events (`Effects`), all in the caller's transaction; the caller commits.

- A stage is the steps that share an order. Its applicable steps (their condition is not false)
  each get one task per eligible approver, or one unassigned task when there is none.
- One approval settles its step: the step's other tasks are skipped. An `all` stage moves on once
  every step is settled; an `any` stage on its first approval, skipping the rest.
- A rejection or a return ends the review at once; the other open tasks are cancelled.
"""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import (
    INSTANCE,
    TASK,
    ActionType,
    InstanceStatus,
    ParallelMode,
    TaskStatus,
)
from app.modules.approvals.models import WorkflowInstance, WorkflowStep, WorkflowTask
from app.modules.approvals.repositories.workflows import WorkflowRepository
from app.modules.approvals.services.conditions import applies
from app.modules.approvals.services.effects import Effects
from app.modules.approvals.services.routing import Router
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import AMOUNT, CURRENCY, Outcome
from app.shared.services.scope import DataScope, OrgScope

_OUTCOMES = {
    InstanceStatus.APPROVED: Outcome.APPROVED,
    InstanceStatus.REJECTED: Outcome.REJECTED,
    InstanceStatus.RETURNED: Outcome.RETURNED,
    InstanceStatus.CANCELLED: Outcome.CANCELLED,
}


class Engine(Effects):
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, now: datetime | None = None
    ) -> None:
        super().__init__(session, registry, now)
        self.router = Router(session, registry)

    async def steps(self, instance: WorkflowInstance) -> list[WorkflowStep]:
        scope = OrgScope(instance.organization_id, DataScope.ORGANIZATION)
        return await WorkflowRepository(self.session, scope).steps(instance.workflow_version_id)

    async def advance(
        self, instance: WorkflowInstance, tasks: list[WorkflowTask], actor: uuid.UUID | None
    ) -> None:
        """Opens the next stage after the current one that has an applicable step, or approves the
        instance when none is left."""
        after = instance.current_step_order or 0
        kinds = {
            name: fact.kind
            for name, fact in self.registry.approvals.types[instance.entity_type].all_facts.items()
        }
        facts = {**instance.facts, AMOUNT: instance.amount, CURRENCY: instance.currency_code}
        steps = [step for step in await self.steps(instance) if step.step_order > after]
        for order in sorted({step.step_order for step in steps}):
            stage = [step for step in steps if step.step_order == order]
            applicable = [step for step in stage if applies(step.condition, facts, kinds)]
            if applicable:
                instance.current_step_order = order
                context = await self.router.context(instance)
                for step in applicable:
                    approvers = await self.router.approvers(instance, step, context)
                    tasks.extend(await self._open(instance, step, approvers))
                return
        await self.close(instance, tasks, "approve", actor, None)

    async def _open(
        self, instance: WorkflowInstance, step: WorkflowStep, approvers: list[uuid.UUID]
    ) -> list[WorkflowTask]:
        due = self.now + timedelta(hours=step.sla_hours) if step.sla_hours else None
        opened = []
        assignees: list[uuid.UUID | None] = [*approvers] or [None]
        for assignee in assignees:
            task = WorkflowTask(
                id=uuid.uuid7(),
                organization_id=instance.organization_id,
                workflow_instance_id=instance.id,
                workflow_step_id=step.id,
                assignee_user_id=assignee,
                status=TaskStatus.PENDING,
                due_at=due,
            )
            self.session.add(task)
            opened.append(task)
            if assignee is not None:
                await self.announce(instance, task, assignee)
        return opened

    def end_task(self, task: WorkflowTask, action: str) -> None:
        task.status = TASK.target(action, task.status)
        task.acted_at = self.now

    async def decide(
        self,
        instance: WorkflowInstance,
        tasks: list[WorkflowTask],
        task: WorkflowTask,
        action: ActionType,
        *,
        actor: uuid.UUID,
        on_behalf_of: uuid.UUID | None,
        comment: str | None,
    ) -> None:
        """Approve, reject, or return one task."""
        self.end_task(task, action)
        self.record(instance, action, actor, task=task, on_behalf_of=on_behalf_of, comment=comment)
        if action is not ActionType.APPROVE:
            await self.close(instance, tasks, action, actor, comment)
            return
        stage = {
            step.id: step
            for step in await self.steps(instance)
            if step.step_order == instance.current_step_order
        }
        whole_stage = stage[task.workflow_step_id].parallel_mode == ParallelMode.ANY
        for other in tasks:
            settled = other.workflow_step_id == task.workflow_step_id or whole_stage
            if other.status == TaskStatus.PENDING and other.workflow_step_id in stage and settled:
                self.end_task(other, "skip")
        if not any(t.status == TaskStatus.PENDING and t.workflow_step_id in stage for t in tasks):
            await self.advance(instance, tasks, actor)

    async def close(
        self,
        instance: WorkflowInstance,
        tasks: list[WorkflowTask],
        action: str,
        actor: uuid.UUID | None,
        comment: str | None,
    ) -> None:
        """Approves, rejects, returns, or cancels the instance; its open tasks are cancelled."""
        status = INSTANCE.target(action, instance.status)
        for task in tasks:
            if task.status == TaskStatus.PENDING:
                self.end_task(task, "cancel")
        instance.status = status
        instance.current_step_order = None
        instance.completed_at = None if status == InstanceStatus.RETURNED else self.now
        await self.hook(instance, _OUTCOMES[status], actor, comment)
        await self.publish(instance, status)
