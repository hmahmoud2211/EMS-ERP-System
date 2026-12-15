"""The escalation job (ARCHITECTURE §10, §16, D-089): every 15 minutes, overdue tasks escalate.

A pending task past its deadline escalates once, by its step's rule:

- `notify`: an `approvals.task.overdue` event, which `notifications` delivers;
- `reassign_to_manager`: the task goes to the assignee's line manager, with a new deadline. Without
  an eligible manager, or for a task nobody holds, it notifies instead.

Instances that an approver holds at that moment are skipped and come back on the next run. Each
batch commits on its own, so a failure loses no earlier batch.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.approvals.enums import ActionType, EscalationAction, TaskStatus
from app.modules.approvals.events import TASK_OVERDUE, TaskOverdue
from app.modules.approvals.models import WorkflowInstance, WorkflowStep, WorkflowTask
from app.modules.approvals.services.engine import Engine
from app.modules.approvals.services.handover import hand_over
from app.modules.employees.interface import manager_accounts
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 100


async def _overdue(session: AsyncSession, now: datetime) -> list[tuple[uuid.UUID, uuid.UUID]]:
    """`(task id, instance id)` of the oldest overdue tasks whose step escalates."""
    statement = (
        select(WorkflowTask.id, WorkflowTask.workflow_instance_id)
        .join(WorkflowStep, WorkflowStep.id == WorkflowTask.workflow_step_id)
        .where(
            WorkflowTask.status == TaskStatus.PENDING,
            WorkflowTask.escalated_at.is_(None),
            WorkflowTask.due_at <= now,
            WorkflowStep.escalation_action != EscalationAction.NONE,
        )
        .order_by(WorkflowTask.due_at)
        .limit(BATCH_SIZE)
    )
    return [(row[0], row[1]) for row in await session.execute(statement)]


async def _manager_of(
    session: AsyncSession, registry: ModuleRegistry, instance: WorkflowInstance, user_id: uuid.UUID
) -> uuid.UUID | None:
    provider = registry.placement_provider
    if provider is None:
        return None
    placement = await provider.placement(session, instance.organization_id, user_id)
    if placement is None:
        return None
    managers = await manager_accounts(session, instance.organization_id, placement.employee_id)
    return managers[0] if managers else None


async def _escalate(engine: Engine, task_id: uuid.UUID, instance_id: uuid.UUID) -> bool:
    session = engine.session
    statement = (
        select(WorkflowInstance)
        .where(WorkflowInstance.id == instance_id)
        .with_for_update(skip_locked=True)
    )
    instance = (await session.execute(statement)).scalar_one_or_none()
    if instance is None:
        return False
    tasks_statement = (
        select(WorkflowTask)
        .where(WorkflowTask.workflow_instance_id == instance.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    tasks = list((await session.execute(tasks_statement)).scalars())
    task = next(task for task in tasks if task.id == task_id)
    due = task.due_at
    if task.status != TaskStatus.PENDING or task.escalated_at or due is None or due > engine.now:
        return False
    step = await session.get_one(WorkflowStep, task.workflow_step_id)
    assignee = task.assignee_user_id
    if step.escalation_action == EscalationAction.REASSIGN_TO_MANAGER and assignee is not None:
        manager = await _manager_of(session, engine.registry, instance, assignee)
        if manager is not None and await engine.router.eligible(instance, [manager]):
            await hand_over(
                engine,
                instance,
                tasks,
                task,
                target=manager,
                action=ActionType.ESCALATE,
                actor=None,
                step=step,
            )
            return True
    task.escalated_at = engine.now
    engine.record(instance, ActionType.ESCALATE, None, task=task)
    payload = TaskOverdue(
        workflow_task_id=task.id, workflow_instance_id=instance.id, assignee_user_id=assignee
    )
    await emit(
        session,
        TASK_OVERDUE,
        payload,
        aggregate_id=task.id,
        organization_id=instance.organization_id,
    )
    return True


async def escalate_overdue(
    session_factory: async_sessionmaker[AsyncSession],
    registry: ModuleRegistry,
    now: datetime | None = None,
) -> int:
    """Escalates every overdue task it can lock; returns how many escalated."""
    escalated = 0
    while True:
        async with session_factory() as session:
            engine = Engine(session, registry, now or datetime.now(UTC))
            due = await _overdue(session, engine.now)
            done = [await _escalate(engine, task_id, instance_id) for task_id, instance_id in due]
            await session.commit()
        escalated += sum(done)
        if len(due) < BATCH_SIZE or not any(done):
            return escalated


async def _run(context: JobContext) -> int:
    return await escalate_overdue(context.sessions, context.registry)


ESCALATION_JOB: Final = ScheduledJob("approvals.escalate_overdue", timedelta(minutes=15), _run)
