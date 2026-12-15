"""The engine: stages, parallel steps, conditions, decisions, and the owning module's hook (D-089).

The tests drive it as the owning module (`Submissions`) and the approvers (`Engine.decide`) do;
the HTTP side has its own tests.
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.approvals.enums import ActionType, InstanceStatus, ParallelMode, VersionStatus
from app.modules.approvals.events import TASK_ASSIGNED
from app.modules.approvals.models import WorkflowDefinition, WorkflowVersion
from app.modules.approvals.tests.support import (
    HookLog,
    Review,
    Staff,
    add_version,
    published_workflow,
    step,
    subject,
    user_step,
)
from app.shared.models.outbox import OutboxEvent
from app.shared.services.approvables import Outcome

APPROVE, REJECT, RETURN = ActionType.APPROVE, ActionType.REJECT, ActionType.RETURN
BIG = {"field": "amount", "op": "gte", "value": "50000", "currency": "EGP"}
TRAVEL = {"field": "category", "op": "eq", "value": "travel"}


async def _events(session: AsyncSession, organization_id: uuid.UUID) -> list[OutboxEvent]:
    statement = (
        select(OutboxEvent)
        .where(OutboxEvent.organization_id == organization_id)
        .where(OutboxEvent.event_type.startswith("approvals."))
        .order_by(OutboxEvent.id)
    )
    return list((await session.execute(statement)).scalars())


async def test_stages_run_one_after_another(
    db_session: AsyncSession, staff: Staff, review: Review, hook_log: HookLog, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, first, second = [await staff.person() for _ in range(3)]
    workflow = await published_workflow(
        db_session, org, [user_step(1, first), user_step(2, second)]
    )
    instance = await review.submit(subject(org, requester), workflow)
    assert (instance.status, instance.current_step_order) == (InstanceStatus.IN_REVIEW, 1)
    assert list(await review.pending(instance)) == [first.user_id]
    await review.decide(instance, first)
    assert (instance.status, instance.current_step_order) == (InstanceStatus.IN_REVIEW, 2)
    assert list(await review.pending(instance)) == [second.user_id]
    await review.decide(instance, second)
    ended: tuple[str, int | None] = (instance.status, instance.current_step_order)
    assert ended == (InstanceStatus.APPROVED, None)
    assert instance.completed_at is not None
    assert hook_log.kinds == [Outcome.SUBMITTED, Outcome.APPROVED]
    assert hook_log.outcomes[-1].actor_user_id == second.user_id
    assert await review.actions(instance) == ["submit", "approve", "approve"]


async def test_an_all_stage_waits_for_every_step(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, a, b, c = [await staff.person() for _ in range(4)]
    steps = [user_step(1, a), user_step(1, b), user_step(2, c)]
    instance = await review.submit(
        subject(org, requester), await published_workflow(db_session, org, steps)
    )
    assert set(await review.pending(instance)) == {a.user_id, b.user_id}
    await review.decide(instance, a)
    assert instance.current_step_order == 1
    assert set(await review.pending(instance)) == {b.user_id}
    await review.decide(instance, b)
    assert set(await review.pending(instance)) == {c.user_id}


async def test_an_any_stage_ends_on_its_first_approval(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, a, b = [await staff.person() for _ in range(3)]
    steps = [user_step(1, a, mode=ParallelMode.ANY), user_step(1, b, mode=ParallelMode.ANY)]
    instance = await review.submit(
        subject(org, requester), await published_workflow(db_session, org, steps)
    )
    await review.decide(instance, b)
    assert instance.status == InstanceStatus.APPROVED
    assert await review.statuses(instance) == [(a.user_id, "skipped"), (b.user_id, "approved")]


async def test_one_approval_settles_a_step_with_several_approvers(
    db_session: AsyncSession,
    factories: AccessFactories,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, a, b = [await staff.person() for _ in range(3)]
    role = await factories.roles.custom(db_session, org, {})
    for holder in (requester, a, b):
        await assign(db_session, holder.user_id, role.id, org)
    steps = [step(1, "role_in_scope", {"role": role.code})]
    instance = await review.submit(
        subject(org, requester), await published_workflow(db_session, org, steps)
    )
    assert set(await review.pending(instance)) == {a.user_id, b.user_id}
    await review.decide(instance, a)
    assert instance.status == InstanceStatus.APPROVED
    assert sorted(await review.statuses(instance)) == sorted(
        [(a.user_id, "approved"), (b.user_id, "skipped")]
    )


@pytest.mark.parametrize(
    ("amount", "currency", "applies"),
    [("1000.00", "EGP", False), ("50000", "EGP", True), ("1000", "USD", True), (None, None, True)],
)
async def test_a_step_applies_unless_its_condition_is_false(
    db_session: AsyncSession,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
    amount: str | None,
    currency: str | None,
    applies: bool,
) -> None:
    """An amount in another currency, or none, leaves the condition unknown: the step applies."""
    org = org_a.organization_id
    requester, large, every = [await staff.person() for _ in range(3)]
    steps = [user_step(1, large, condition=BIG), user_step(2, every)]
    workflow = await published_workflow(db_session, org, steps)
    instance = await review.submit(
        subject(org, requester, amount=amount, currency=currency), workflow
    )
    expected = large if applies else every
    assert list(await review.pending(instance)) == [expected.user_id]
    assert instance.current_step_order == (1 if applies else 2)


async def test_a_record_no_step_applies_to_is_approved_at_once(
    db_session: AsyncSession, staff: Staff, review: Review, hook_log: HookLog, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    workflow = await published_workflow(db_session, org, [user_step(1, approver, condition=TRAVEL)])
    instance = await review.submit(subject(org, requester, category="it"), workflow)
    assert instance.status == InstanceStatus.APPROVED
    assert await review.tasks(instance) == []
    assert hook_log.kinds == [Outcome.SUBMITTED, Outcome.APPROVED]
    assert hook_log.outcomes[-1].actor_user_id == requester.user_id


async def test_a_rejection_ends_the_review(
    db_session: AsyncSession, staff: Staff, review: Review, hook_log: HookLog, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, a, b, c = [await staff.person() for _ in range(4)]
    steps = [user_step(1, a), user_step(1, b), user_step(2, c)]
    instance = await review.submit(
        subject(org, requester), await published_workflow(db_session, org, steps)
    )
    await review.decide(instance, a, REJECT, "Synthetic reason")
    assert instance.status == InstanceStatus.REJECTED
    assert instance.completed_at is not None
    assert await review.statuses(instance) == [(a.user_id, "rejected"), (b.user_id, "cancelled")]
    assert hook_log.outcomes[-1].outcome is Outcome.REJECTED
    assert hook_log.outcomes[-1].comment == "Synthetic reason"


async def test_a_returned_record_is_resubmitted_under_the_same_version(
    db_session: AsyncSession, staff: Staff, review: Review, hook_log: HookLog, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, first, later = [await staff.person() for _ in range(3)]
    workflow = await published_workflow(db_session, org, [user_step(1, first)])
    record = subject(org, requester)
    instance = await review.submit(record, workflow)
    await review.decide(instance, first, RETURN, "Synthetic: add the quotation")
    assert (instance.status, instance.completed_at) == (InstanceStatus.RETURNED, None)
    # A new version is published meanwhile: the record stays on the one it was submitted under.
    definition = await db_session.get_one(WorkflowDefinition, workflow)
    v1 = (await db_session.execute(select(WorkflowVersion))).scalars().all()
    for version in v1:
        if version.workflow_definition_id == workflow:
            version.status = VersionStatus.RETIRED
    await db_session.flush()
    await add_version(db_session, definition, [user_step(1, later)], version_no=2)
    resubmitted = await review.submissions().resubmit(record, requester.user_id)
    assert resubmitted.id == instance.id
    assert (instance.status, instance.current_step_order) == (InstanceStatus.IN_REVIEW, 1)
    assert list(await review.pending(instance)) == [first.user_id]
    await review.decide(instance, first)
    assert hook_log.kinds == [
        Outcome.SUBMITTED,
        Outcome.RETURNED,
        Outcome.SUBMITTED,
        Outcome.APPROVED,
    ]
    assert await review.actions(instance) == ["submit", "return", "resubmit", "approve"]


async def test_resubmitting_takes_the_new_snapshot(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, travel, every = [await staff.person() for _ in range(3)]
    steps = [user_step(1, travel, condition=TRAVEL), user_step(2, every)]
    workflow = await published_workflow(db_session, org, steps)
    entity_id = uuid.uuid7()
    instance = await review.submit(
        subject(org, requester, entity_id=entity_id, category="it"), workflow
    )
    await review.decide(instance, every, RETURN, "Synthetic: it is travel")
    changed = subject(org, requester, entity_id=entity_id, category="travel", amount="10")
    await review.submissions().resubmit(changed, requester.user_id)
    assert list(await review.pending(instance)) == [travel.user_id]
    assert instance.facts["category"] == "travel"
    assert instance.amount == Decimal(10)


async def test_the_events_carry_ids_only(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    workflow = await published_workflow(db_session, org, [user_step(1, approver)])
    instance = await review.submit(subject(org, requester, amount="99.00"), workflow)
    await review.decide(instance, approver)
    events = await _events(db_session, org)
    assert [event.event_type for event in events] == [
        TASK_ASSIGNED.name,
        "approvals.instance.approved",
    ]
    assigned, approved = (event.payload for event in events)
    task = (await review.tasks(instance))[0]
    assert assigned == {
        "workflow_task_id": str(task.id),
        "workflow_instance_id": str(instance.id),
        "assignee_user_id": str(approver.user_id),
    }
    assert approved["status"] == "approved"
    assert "amount" not in approved
    assert "reference" not in approved
