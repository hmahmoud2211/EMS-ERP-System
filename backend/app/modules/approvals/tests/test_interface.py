"""What other modules ask `approvals` about their records (ARCHITECTURE §10, D-089, D-092).

`test_submissions.py` covers submitting, resubmitting, and cancelling.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.core.security import Principal
from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals.enums import ActionType, ParallelMode
from app.modules.approvals.interface import acted_on, available_types, current_approval, reviews
from app.modules.approvals.models import ApprovalDelegation, WorkflowDefinition, WorkflowInstance
from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import (
    OTHER_TYPE,
    TEST_TYPE,
    Person,
    Review,
    Staff,
    published_workflow,
    subject,
    user_step,
)
from app.shared.registries import ModuleRegistry


async def _reads(review: Review, instance: WorkflowInstance, *people: Person) -> list[bool]:
    return [
        await reviews(
            review.session,
            instance.organization_id,
            person.user_id,
            instance.entity_type,
            instance.entity_id,
        )
        for person in people
    ]


async def _delegation(
    session: AsyncSession, organization_id: uuid.UUID, of: Person, to: Person, *, days: int
) -> None:
    """One that starts `days` from now, for two days."""
    starts_at = datetime.now(UTC) + timedelta(days=days)
    session.add(
        ApprovalDelegation(
            organization_id=organization_id,
            delegator_user_id=of.user_id,
            delegate_user_id=to.user_id,
            starts_at=starts_at,
            ends_at=starts_at + timedelta(days=2),
        )
    )
    await session.flush()


async def test_reviewers_are_those_whose_turn_it_is_or_was(staff: Staff, review: Review) -> None:
    requester, first, second, stranger = [await staff.person() for _ in range(4)]
    workflow = await published_workflow(
        review.session, review.organization_id, [user_step(1, first), user_step(2, second)]
    )
    record = subject(review.organization_id, requester)
    instance = await review.submit(record, workflow)
    everyone = (first, second, requester, stranger)
    assert await _reads(review, instance, *everyone) == [True, False, False, False]
    await review.decide(instance, first)
    assert await _reads(review, instance, *everyone) == [True, True, False, False]
    await review.decide(instance, second)  # Approved: nobody reviews it any more.
    assert await _reads(review, instance, *everyone) == [False, False, False, False]


async def test_whoever_returned_a_record_still_reviews_it(staff: Staff, review: Review) -> None:
    requester, approver = await staff.person(), await staff.person()
    workflow = await published_workflow(
        review.session, review.organization_id, [user_step(1, approver)]
    )
    instance = await review.submit(subject(review.organization_id, requester), workflow)
    await review.decide(instance, approver, ActionType.RETURN, "Synthetic reason")
    assert await _reads(review, instance, approver) == [True]


async def test_an_approver_whose_task_was_skipped_is_no_reviewer(
    staff: Staff, review: Review
) -> None:
    requester, first, second, last = [await staff.person() for _ in range(4)]
    steps = [
        user_step(1, first, mode=ParallelMode.ANY),
        user_step(1, second, mode=ParallelMode.ANY),
        user_step(2, last),
    ]
    workflow = await published_workflow(review.session, review.organization_id, steps)
    instance = await review.submit(subject(review.organization_id, requester), workflow)
    assert await _reads(review, instance, first, second) == [True, True]
    await review.decide(instance, first)
    assert await _reads(review, instance, first, second) == [True, False]


async def test_who_acted_on_a_record(staff: Staff, review: Review) -> None:
    """And on whose behalf, not whoever still may."""
    requester, approver, delegate, last = [await staff.person() for _ in range(4)]
    await _delegation(review.session, review.organization_id, approver, delegate, days=-1)
    workflow = await published_workflow(
        review.session, review.organization_id, [user_step(1, approver), user_step(2, last)]
    )
    instance = await review.submit(subject(review.organization_id, requester), workflow)
    await review.decide(instance, approver, by=delegate)

    async def acted(organization_id: uuid.UUID) -> set[uuid.UUID]:
        record = instance.entity_type, instance.entity_id
        return await acted_on(review.session, organization_id, *record)

    people = await acted(review.organization_id)
    assert {approver.user_id, delegate.user_id} <= people
    assert last.user_id not in people
    assert await acted(uuid.uuid7()) == set()


@pytest.mark.parametrize(("days", "reads"), [(-1, True), (1, False), (-5, False)])
async def test_a_delegate_reviews_only_while_the_delegation_runs(
    staff: Staff, review: Review, days: int, reads: bool
) -> None:
    requester, approver, delegate = [await staff.person() for _ in range(3)]
    await _delegation(review.session, review.organization_id, approver, delegate, days=days)
    workflow = await published_workflow(
        review.session, review.organization_id, [user_step(1, approver)]
    )
    instance = await review.submit(subject(review.organization_id, requester), workflow)
    assert await _reads(review, instance, delegate) == [reads]


async def test_reviewing_one_record_says_nothing_of_another(
    staff: Staff, review: Review, org_b: AccessRecords
) -> None:
    requester, approver = await staff.person(), await staff.person()
    workflow = await published_workflow(
        review.session, review.organization_id, [user_step(1, approver)]
    )
    instance = await review.submit(subject(review.organization_id, requester), workflow)
    session, user_id = review.session, approver.user_id
    organization_id, entity_id = review.organization_id, instance.entity_id
    assert await reviews(session, organization_id, user_id, TEST_TYPE, entity_id)
    assert not await reviews(session, organization_id, user_id, TEST_TYPE, uuid.uuid7())
    assert not await reviews(session, organization_id, user_id, OTHER_TYPE, entity_id)
    assert not await reviews(session, org_b.organization_id, user_id, TEST_TYPE, entity_id)


async def test_offers_the_request_types_a_record_can_be_raised_as(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    org_a: AccessRecords,
    org_b: AccessRecords,
    staff: Staff,
) -> None:
    approver = await staff.person()
    organization_id = org_a.organization_id

    async def kind(
        entity_type: str = TEST_TYPE, organization: uuid.UUID = organization_id, **values: object
    ) -> tuple[uuid.UUID, uuid.UUID]:
        workflow = await published_workflow(
            db_session, organization, [user_step(1, approver)], entity_type=entity_type
        )
        record = await request_type(
            db_session, organization, workflow, None, entity_type=entity_type, **values
        )
        return record.id, workflow

    second, second_workflow = await kind(display_order=2)
    first, first_workflow = await kind(display_order=1)
    await kind(active=False)
    await kind(OTHER_TYPE)
    await kind(organization=org_b.organization_id)
    _, switched_off = await kind()
    definition = await db_session.get_one(WorkflowDefinition, switched_off)
    definition.active = False
    await db_session.flush()
    member = Member(Principal(approver.user_id), organization_id)
    offered = await available_types(db_session, registry, member, TEST_TYPE)
    assert [(each.id, each.workflow_definition_id) for each in offered] == [
        (first, first_workflow),
        (second, second_workflow),
    ]


async def test_the_state_names_who_asked_and_how(
    staff: Staff, review: Review, db_session: AsyncSession
) -> None:
    """A module needs both to send a returned record back as it was first sent."""
    requester, approver = await staff.person(), await staff.person()
    organization_id = review.organization_id
    workflow = await published_workflow(db_session, organization_id, [user_step(1, approver)])
    kind = await request_type(db_session, organization_id, workflow, None, entity_type=TEST_TYPE)
    record = subject(organization_id, requester)
    instance = await review.submit(record, workflow)
    instance.request_type_id = kind.id
    await db_session.flush()
    state = await current_approval(db_session, organization_id, TEST_TYPE, record.entity_id)
    assert state is not None
    assert (state.requester_user_id, state.request_type_id) == (requester.user_id, kind.id)
    statement = select(WorkflowInstance.id).where(WorkflowInstance.entity_id == record.entity_id)
    assert state.workflow_instance_id == (await db_session.execute(statement)).scalar_one()
    assert await current_approval(db_session, organization_id, TEST_TYPE, uuid.uuid7()) is None
