"""The escalation job (D-089): an overdue task escalates once, by its step's rule.

The job opens its own sessions; here they share the test's connection, so its commits release
savepoints and everything still rolls back.
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals.enums import EscalationAction
from app.modules.approvals.events import TASK_ASSIGNED, TASK_OVERDUE
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.services import escalation
from app.modules.approvals.services.escalation import ESCALATION_JOB, escalate_overdue
from app.modules.approvals.tests.support import (
    Person,
    Review,
    Staff,
    published_workflow,
    step,
    subject,
    user_step,
)
from app.shared.models.outbox import OutboxEvent
from app.shared.registries import ModuleRegistry

NOTIFY, TO_MANAGER = EscalationAction.NOTIFY, EscalationAction.REASSIGN_TO_MANAGER
LATER = timedelta(hours=3)


def _sessions(session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    connection = session.bind
    assert isinstance(connection, AsyncConnection)
    return async_sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
        autoflush=False,
    )


async def _overdue_instance(
    session: AsyncSession,
    review: Review,
    requester: Person,
    approver: Person | None,
    escalation: EscalationAction,
) -> WorkflowInstance:
    """A request whose one task is due in two hours, assigned to `approver` (or to nobody)."""
    org = review.organization_id
    first = (
        user_step(1, approver, sla_hours=2, escalation=escalation)
        if approver is not None
        else step(1, "direct_manager", sla_hours=2, escalation=escalation)
    )
    workflow = await published_workflow(session, org, [first])
    instance = await review.submit(subject(org, requester), workflow)
    await session.commit()
    return instance


async def _event_types(session: AsyncSession, org: AccessRecords) -> list[str]:
    statement = (
        select(OutboxEvent.event_type)
        .where(OutboxEvent.organization_id == org.organization_id)
        .order_by(OutboxEvent.id)
    )
    return list((await session.execute(statement)).scalars())


async def test_an_overdue_task_notifies_once(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    requester, approver = await staff.person(), await staff.person()
    instance = await _overdue_instance(db_session, review, requester, approver, NOTIFY)
    sessions = _sessions(db_session)
    assert await escalate_overdue(sessions, registry, datetime.now(UTC)) == 0
    now = datetime.now(UTC) + LATER
    assert await escalate_overdue(sessions, registry, now) == 1
    (task,) = await review.tasks(instance)
    assert (task.assignee_user_id, task.escalated_at) == (approver.user_id, now)
    assert await review.actions(instance) == ["submit", "escalate"]
    assert (await _event_types(db_session, org_a))[-1] == TASK_OVERDUE.name
    assert await escalate_overdue(sessions, registry, now + LATER) == 0


async def test_an_overdue_task_goes_to_the_approvers_manager(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    requester, manager = await staff.person(), await staff.person()
    approver = await staff.person(manager=manager)
    instance = await _overdue_instance(db_session, review, requester, approver, TO_MANAGER)
    now = datetime.now(UTC) + LATER
    assert await ESCALATION_JOB.run(_sessions(db_session), registry) == 0
    assert await escalate_overdue(_sessions(db_session), registry, now) == 1
    (task,) = await review.tasks(instance)
    assert (task.assignee_user_id, task.delegated_from_user_id) == (
        manager.user_id,
        approver.user_id,
    )
    assert (task.escalated_at, task.due_at) == (now, now + timedelta(hours=2))
    assert await review.actions(instance) == ["submit", "escalate"]
    assert (await _event_types(db_session, org_a))[-1] == TASK_ASSIGNED.name
    await review.decide(instance, manager)
    assert instance.status == "approved"


async def test_without_an_eligible_manager_it_notifies(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    """No manager, a manager who requested the record, or a task nobody holds."""
    boss = await staff.person()
    cases = [
        (await staff.person(), await staff.person()),
        (boss, await staff.person(manager=boss)),
        (await staff.person(), None),
    ]
    instances = [
        await _overdue_instance(db_session, review, requester, approver, TO_MANAGER)
        for requester, approver in cases
    ]
    now = datetime.now(UTC) + LATER
    assert await escalate_overdue(_sessions(db_session), registry, now) == 3
    for instance, (_, approver) in zip(instances, cases, strict=True):
        (task,) = await review.tasks(instance)
        expected = approver.user_id if approver is not None else None
        assert (task.assignee_user_id, task.escalated_at) == (expected, now)
    assert (await _event_types(db_session, org_a)).count(TASK_OVERDUE.name) == 3


async def test_a_step_that_does_not_escalate_is_left_alone(
    db_session: AsyncSession, registry: ModuleRegistry, staff: Staff, review: Review
) -> None:
    requester, approver = await staff.person(), await staff.person()
    instance = await _overdue_instance(
        db_session, review, requester, approver, EscalationAction.NONE
    )
    assert await escalate_overdue(_sessions(db_session), registry, datetime.now(UTC) + LATER) == 0
    (task,) = await review.tasks(instance)
    assert task.escalated_at is None


async def test_escalated_tasks_never_hold_back_newer_ones(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    staff: Staff,
    review: Review,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A task that notified stays overdue, and pending: the next batch must look past it."""
    monkeypatch.setattr(escalation, "BATCH_SIZE", 1)
    requester, approver = await staff.person(), await staff.person()
    older = await _overdue_instance(db_session, review, requester, approver, NOTIFY)
    now = datetime.now(UTC) + LATER
    assert await escalate_overdue(_sessions(db_session), registry, now) == 1
    newer = await _overdue_instance(db_session, review, requester, approver, NOTIFY)
    assert await escalate_overdue(_sessions(db_session), registry, now + LATER) == 1
    for instance in (older, newer):
        (task,) = await review.tasks(instance)
        assert task.escalated_at is not None
