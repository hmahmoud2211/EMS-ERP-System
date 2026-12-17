"""Whom the module's events tell, and where the notification leads (D-091).

Each test calls the types' `describe` with the event the engine emitted, as the dispatcher would.
"""

import string
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.modules.access.tests.factories import AccessRecords, assign, template_id
from app.modules.approvals.enums import ActionType, EscalationAction
from app.modules.approvals.events import INSTANCE_EVENTS, TASK_ASSIGNED, TASK_OVERDUE
from app.modules.approvals.models import (
    GENERIC_REQUEST,
    ApprovalDelegation,
    WorkflowInstance,
)
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.services.escalation import escalate_overdue
from app.modules.approvals.services.handover import hand_over
from app.modules.approvals.tests.requests import form_version, request_type, submitted_request
from app.modules.approvals.tests.support import (
    Person,
    Review,
    Staff,
    published_workflow,
    step,
    subject,
    user_step,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.notification_types import NotificationMessage, Priority
from app.shared.services.outbox import EventType
from tests.support.events import latest_event
from tests.support.jobs import job_sessions

ASSIGNED, OVERDUE = "approvals.task_assigned", "approvals.task_overdue"
UNASSIGNED = "approvals.task_unassigned"
LATER = timedelta(hours=3)
type Describe = Callable[[str, EventType[Any]], Any]


@pytest.fixture
def described(db_session: AsyncSession, registry: ModuleRegistry) -> Describe:
    """`described(code, event_type)`: what the type says of the latest such event."""

    async def describe(code: str, event_type: EventType[Any]) -> NotificationMessage | None:
        kind = registry.notifications.types[code]
        assert kind.event_type == event_type
        return await kind.describe(db_session, await latest_event(db_session, event_type))

    return describe


async def _submitted(
    review: Review, requester: Person, first: dict[str, Any], **options: Any
) -> WorkflowInstance:
    workflow = await published_workflow(review.session, review.organization_id, [first])
    return await review.submit(subject(review.organization_id, requester, **options), workflow)


async def _delegate(
    session: AsyncSession, organization_id: uuid.UUID, of: Person, to: Person, **values: Any
) -> None:
    now = datetime.now(UTC)
    defaults = {"starts_at": now - timedelta(days=1), "ends_at": now + timedelta(days=1)}
    session.add(
        ApprovalDelegation(
            organization_id=organization_id,
            delegator_user_id=of.user_id,
            delegate_user_id=to.user_id,
            **(defaults | values),
        )
    )
    await session.flush()


async def test_an_assigned_task_tells_its_assignee(
    staff: Staff, review: Review, described: Describe, registry: ModuleRegistry
) -> None:
    requester, approver = await staff.person(), await staff.person()
    instance = await _submitted(review, requester, user_step(1, approver))
    (task,) = await review.tasks(instance)
    message = await described(ASSIGNED, TASK_ASSIGNED)
    assert message.recipient_user_ids == {approver.user_id}
    assert (message.entity_type, message.entity_id) == ("approvals.workflow_task", task.id)
    assert message.params == {"reference": instance.reference}
    kind = registry.notifications.types[ASSIGNED]
    assert kind.link_for(message) == f"/requests/tasks/{task.id}"


async def test_running_delegates_are_told_too(
    db_session: AsyncSession, staff: Staff, review: Review, described: Describe
) -> None:
    """Only those whose delegation runs now and covers the request, and never the requester."""
    requester, approver = await staff.person(), await staff.person()
    covering, expired, revoked, future, other_type = [await staff.person() for _ in range(5)]
    org, now = review.organization_id, datetime.now(UTC)
    generic = await published_workflow(
        db_session, org, [user_step(1, approver)], entity_type=GENERIC_REQUEST
    )
    form = await form_version(db_session, org)
    kind = await request_type(db_session, org, generic, form.form_definition_id)
    await _delegate(db_session, org, approver, covering)
    await _delegate(db_session, org, approver, covering)
    await _delegate(db_session, org, approver, requester)
    await _delegate(db_session, org, approver, expired, ends_at=now - timedelta(hours=1))
    await _delegate(db_session, org, approver, revoked, revoked_at=now)
    await _delegate(db_session, org, approver, future, starts_at=now + timedelta(hours=1))
    await _delegate(db_session, org, approver, other_type, request_type_id=kind.id)
    await _submitted(review, requester, user_step(1, approver))
    message = await described(ASSIGNED, TASK_ASSIGNED)
    assert message.recipient_user_ids == {approver.user_id, covering.user_id}


async def test_a_task_settled_or_handed_over_meanwhile_tells_nobody(
    db_session: AsyncSession, staff: Staff, review: Review, described: Describe
) -> None:
    requester, approver, colleague = [await staff.person() for _ in range(3)]
    instance = await _submitted(review, requester, user_step(1, approver))
    first = await latest_event(db_session, TASK_ASSIGNED)
    kind = review.registry.notifications.types[ASSIGNED]
    engine = review.submissions().engine
    tasks = await review.tasks(instance)
    await hand_over(
        engine,
        instance,
        tasks,
        tasks[0],
        target=colleague.user_id,
        action=ActionType.REASSIGN,
        actor=None,
    )
    await db_session.flush()
    assert await kind.describe(db_session, first) is None
    message = await described(ASSIGNED, TASK_ASSIGNED)
    assert message.recipient_user_ids == {colleague.user_id}
    await review.decide(instance, colleague)
    assert await described(ASSIGNED, TASK_ASSIGNED) is None


async def _overdue(review: Review, requester: Person, first: dict[str, Any]) -> WorkflowInstance:
    instance = await _submitted(review, requester, first)
    await review.session.commit()
    sessions = job_sessions(review.session)
    assert await escalate_overdue(sessions, review.registry, datetime.now(UTC) + LATER) == 1
    return instance


async def test_an_overdue_task_tells_its_assignee(
    staff: Staff, review: Review, described: Describe, registry: ModuleRegistry
) -> None:
    requester, approver = await staff.person(), await staff.person()
    notify = EscalationAction.NOTIFY
    await _overdue(review, requester, user_step(1, approver, sla_hours=2, escalation=notify))
    message = await described(OVERDUE, TASK_OVERDUE)
    assert message.recipient_user_ids == {approver.user_id}
    assert await described(UNASSIGNED, TASK_OVERDUE) is None
    assert registry.notifications.types[OVERDUE].priority is Priority.HIGH


async def test_an_overdue_task_without_an_approver_tells_the_administrators(
    db_session: AsyncSession,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
    org_b: AccessRecords,
    described: Describe,
    registry: ModuleRegistry,
) -> None:
    requester, admin, elsewhere = [await staff.person() for _ in range(3)]
    super_admin = await template_id(db_session, "super_admin")
    await assign(db_session, admin.user_id, super_admin, org_a.organization_id)
    await assign(db_session, elsewhere.user_id, super_admin, org_b.organization_id)
    instance = await _overdue(
        review,
        requester,
        step(1, "direct_manager", sla_hours=2, escalation=EscalationAction.NOTIFY),
    )
    assert await described(OVERDUE, TASK_OVERDUE) is None
    message = await described(UNASSIGNED, TASK_OVERDUE)
    assert message.recipient_user_ids == {admin.user_id}
    assert message.params == {"reference": instance.reference}
    link = registry.notifications.types[UNASSIGNED].link_for(message)
    assert link == "/requests/unassigned"


@pytest.mark.parametrize(
    ("action", "name"),
    [
        (ActionType.APPROVE, "approved"),
        (ActionType.REJECT, "rejected"),
        (ActionType.RETURN, "returned"),
    ],
)
async def test_a_decision_tells_the_requester(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    staff: Staff,
    review: Review,
    described: Describe,
    action: ActionType,
    name: str,
) -> None:
    requester, approver = await staff.person(), await staff.person()
    org = review.organization_id
    workflow = await published_workflow(
        db_session, org, [user_step(1, approver)], entity_type=GENERIC_REQUEST
    )
    form = await form_version(db_session, org)
    kind = await request_type(db_session, org, workflow, form.form_definition_id)
    record = await submitted_request(db_session, registry, kind, form, requester)
    instance = await InstanceRepository(db_session, org).open_for(GENERIC_REQUEST, record.id)
    assert instance is not None
    await review.decide(instance, approver, action, "Synthetic reason")
    event_type = next(e for s, e in INSTANCE_EVENTS.items() if s.value == name)
    code = f"approvals.request_{name}"
    message = await described(code, event_type)
    assert message.recipient_user_ids == {requester.user_id}
    assert message.params == {"reference": record.number}
    link = registry.notifications.types[code].link_for(message)
    assert link == f"/requests/{record.id}"


async def test_what_nobody_had_to_approve_is_no_news(
    staff: Staff, review: Review, described: Describe
) -> None:
    """The requester saw it approved as they sent it. The event still says so, for whoever goes on
    with the request (D-111)."""
    requester, approver = await staff.person(), await staff.person()
    approved = next(e for s, e in INSTANCE_EVENTS.items() if s.value == "approved")
    workflow = await published_workflow(review.session, review.organization_id, [])
    at_once = await review.submit(subject(review.organization_id, requester), workflow)
    assert at_once.status == "approved"
    assert await described("approvals.request_approved", approved) is None
    decided = await _submitted(review, requester, user_step(1, approver))
    await review.decide(decided, approver)
    assert await described("approvals.request_approved", approved) is not None


async def test_another_modules_record_opens_its_own_route(
    staff: Staff, review: Review, described: Describe, registry: ModuleRegistry
) -> None:
    """The synthetic type declares no route, so its notifications open nothing wrong."""
    requester, approver = await staff.person(), await staff.person()
    instance = await _submitted(review, requester, user_step(1, approver))
    await review.decide(instance, approver)
    code = "approvals.request_approved"
    message = await described(code, next(iter(INSTANCE_EVENTS.values())))
    assert message.entity_id == instance.entity_id
    assert registry.notifications.types[code].link_for(message) is None


async def test_a_request_sent_again_meanwhile_tells_nobody(
    db_session: AsyncSession, staff: Staff, review: Review, described: Describe
) -> None:
    requester, approver = await staff.person(), await staff.person()
    instance = await _submitted(review, requester, user_step(1, approver))
    await review.decide(instance, approver, ActionType.RETURN, "Synthetic reason")
    returned = next(e for s, e in INSTANCE_EVENTS.items() if s.value == "returned")
    assert await described("approvals.request_returned", returned) is not None
    instance.status, instance.current_step_order = "in_review", 1
    await db_session.flush()
    assert await described("approvals.request_returned", returned) is None


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_type_has_its_texts_and_the_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    own = [k for k in registry.notifications.types.values() if k.module_id == "approvals"]
    assert len(own) == 6
    for kind in own:
        for part in ("title", "body", "preview"):
            assert has_message(kind.text_key(part), locale), kind.text_key(part)
        body = translate(kind.text_key("body"), locale)
        assert _placeholders(body) == {"reference"}
        # Email and push carry the preview (requirements §22).
        assert _placeholders(translate(kind.text_key("preview"), locale)) == set()


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}
