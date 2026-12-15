"""What the owning module may do to its record's approval: submit, resubmit, cancel (D-089)."""

import uuid
from collections.abc import Awaitable

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import interface
from app.modules.approvals.enums import ActionType, InstanceStatus
from app.modules.approvals.exceptions import ApprovalsError
from app.modules.approvals.models import WorkflowDefinition
from app.modules.approvals.tests.support import (
    OTHER_TYPE,
    TEST_TYPE,
    HookLog,
    Review,
    Staff,
    published_workflow,
    subject,
    user_step,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject, Outcome


async def _refused(call: Awaitable[object]) -> str:
    with pytest.raises(AppError) as raised:
        await call
    return raised.value.code


async def _workflow(
    session: AsyncSession, staff: Staff, org: AccessRecords, **options: object
) -> tuple[uuid.UUID, ApprovalSubject]:
    requester, approver = await staff.person(), await staff.person()
    workflow = await published_workflow(
        session,
        org.organization_id,
        [user_step(1, approver)],
        **options,  # type: ignore[arg-type]
    )
    return workflow, subject(org.organization_id, requester)


async def test_a_record_is_in_review_once_at_a_time(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a)
    await review.submit(record, workflow)
    code = await _refused(review.submit(record, workflow))
    assert code == ApprovalsError.ALREADY_SUBMITTED


async def test_a_decided_record_may_be_submitted_again(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    requester, approver = await staff.person(), await staff.person()
    org = org_a.organization_id
    workflow = await published_workflow(db_session, org, [user_step(1, approver)])
    record = subject(org, requester)
    first = await review.submit(record, workflow)
    await review.decide(first, approver, ActionType.REJECT, "Synthetic reason")
    second = await review.submit(record, workflow)
    assert second.id != first.id
    state = await interface.current_approval(db_session, org, TEST_TYPE, record.entity_id)
    assert state is not None
    assert (state.workflow_instance_id, state.status) == (second.id, InstanceStatus.IN_REVIEW)


async def test_an_unavailable_workflow_is_refused(
    db_session: AsyncSession,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a)
    definition = await db_session.get_one(WorkflowDefinition, workflow)
    definition.active = False
    await db_session.flush()
    unpublished = WorkflowDefinition(
        id=uuid.uuid7(),
        organization_id=org_a.organization_id,
        code="synthetic_unpublished",
        name_en="Synthetic unpublished",
        entity_type=TEST_TYPE,
    )
    db_session.add(unpublished)
    await db_session.flush()
    elsewhere = await published_workflow(db_session, org_b.organization_id, [])
    for candidate in (workflow, unpublished.id, elsewhere, uuid.uuid7()):
        code = await _refused(review.submit(record, candidate))
        assert code == ApprovalsError.WORKFLOW_UNAVAILABLE


async def test_a_workflow_routes_one_kind_of_record(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    _, record = await _workflow(db_session, staff, org_a)
    other = await published_workflow(db_session, org_a.organization_id, [], entity_type=OTHER_TYPE)
    code = await _refused(review.submit(record, other))
    assert code == ApprovalsError.WORKFLOW_ENTITY_MISMATCH


async def test_resubmitting_needs_a_returned_record(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a)
    requester = record.requester_user_id
    code = await _refused(review.submissions().resubmit(record, requester))
    assert code == ApprovalsError.NOT_SUBMITTED
    await review.submit(record, workflow)
    code = await _refused(review.submissions().resubmit(record, requester))
    assert code == "invalid_state_transition"


async def test_a_record_in_review_is_cancelled_only_where_the_workflow_allows_it(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a)
    await review.submit(record, workflow)
    call = interface.cancel(db_session, review.registry, record, record.requester_user_id)
    assert await _refused(call) == ApprovalsError.CANCEL_IN_REVIEW_FORBIDDEN


async def test_cancelling_in_review_cancels_the_open_tasks(
    db_session: AsyncSession, staff: Staff, review: Review, hook_log: HookLog, org_a: AccessRecords
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a, cancellable_in_review=True)
    instance = await review.submit(record, workflow)
    requester = record.requester_user_id
    state = await interface.cancel(db_session, review.registry, record, requester, "Synthetic")
    assert state.status == InstanceStatus.CANCELLED
    assert state.completed_at is not None
    assert [status for _, status in await review.statuses(instance)] == ["cancelled"]
    assert hook_log.outcomes[-1].outcome is Outcome.CANCELLED
    assert hook_log.outcomes[-1].comment == "Synthetic"


async def test_a_returned_record_may_be_cancelled(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    requester, approver = await staff.person(), await staff.person()
    org = org_a.organization_id
    workflow = await published_workflow(db_session, org, [user_step(1, approver)])
    record = subject(org, requester)
    instance = await review.submit(record, workflow)
    await review.decide(instance, approver, ActionType.RETURN, "Synthetic reason")
    state = await interface.cancel(db_session, review.registry, record, requester.user_id)
    assert state.status == InstanceStatus.CANCELLED
    assert await review.actions(instance) == ["submit", "return", "cancel"]
    code = await _refused(interface.cancel(db_session, review.registry, record, requester.user_id))
    assert code == ApprovalsError.NOT_SUBMITTED


async def test_the_interface_reports_the_state(
    db_session: AsyncSession, staff: Staff, registry: ModuleRegistry, org_a: AccessRecords
) -> None:
    workflow, record = await _workflow(db_session, staff, org_a)
    org = org_a.organization_id
    assert await interface.current_approval(db_session, org, TEST_TYPE, record.entity_id) is None
    state = await interface.submit(db_session, registry, record, workflow)
    assert (state.status, state.current_step_order) == (InstanceStatus.IN_REVIEW, 1)
    elsewhere = await interface.current_approval(
        db_session, uuid.uuid7(), TEST_TYPE, record.entity_id
    )
    assert elsewhere is None


async def test_a_module_must_register_its_type_and_facts(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    """Programming errors, not client ones: they fail loudly."""
    workflow, record = await _workflow(db_session, staff, org_a)
    unknown = ApprovalSubject(
        "approvals.test_unknown",
        uuid.uuid7(),
        record.organization_id,
        record.requester_user_id,
        "TR-UNKNOWN",
    )
    with pytest.raises(ValueError, match="registered"):
        await review.submit(unknown, workflow)
    for facts in ({"colour": "red"}, {"category": "food"}, {"urgent": "yes"}, {"category": True}):
        wrong = subject(org_a.organization_id, await staff.person(), **facts)
        with pytest.raises(ValueError, match="fact"):
            await review.submit(wrong, workflow)
    half = subject(org_a.organization_id, await staff.person(), amount="5", currency="EGP")
    without_currency = ApprovalSubject(
        TEST_TYPE,
        uuid.uuid7(),
        half.organization_id,
        half.requester_user_id,
        "TR-X",
        amount=half.amount,
    )
    with pytest.raises(ValueError, match="currency"):
        await review.submit(without_currency, workflow)
