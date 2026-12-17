"""Whom employee services tell (D-111), and that a message never says what the note does."""

import uuid

from app.core.i18n import SUPPORTED_LOCALES, translate
from app.modules.access.tests.factories import assign
from app.modules.approvals.tests.support import Person
from app.modules.employee_services.enums import OrderStatus
from app.modules.employee_services.events import ORDER_OPENED, OrderChanged
from app.modules.employee_services.permissions import FULFIL, VIEW
from app.modules.employee_services.services.notices import NOTIFICATION_TYPES
from app.modules.employee_services.tests.support import Counter
from app.modules.notifications.tests.support import told_about
from app.shared.services.outbox import Event
from app.shared.services.scope import DataScope
from tests.support.access import Caller


async def told(counter: Counter, record_id: str, kind: str) -> set[uuid.UUID]:
    """Who was told of it, by the module itself rather than by the approval engine."""
    await counter.follow()
    notices = await told_about(counter.agenda.session, uuid.UUID(record_id))
    return {each.recipient_user_id for each in notices if each.type_code == kind}


async def holding(
    counter: Counter,
    permission: str = FULFIL,
    scope: DataScope = DataScope.DEPARTMENT,
    department_id: uuid.UUID | None = None,
) -> Person:
    """Somebody of the department with a role that has the permission. Who is told is found by the
    roles that are assigned, so the grant table isn't enough."""
    agenda = counter.agenda
    person = await agenda.person(department_id=department_id or counter.department_id)
    role = await agenda.staff.factories.roles.custom(
        agenda.session, counter.organization_id, {permission: scope}
    )
    await assign(agenda.session, person.user_id, role.id, counter.organization_id)
    await agenda.session.commit()
    return person


async def test_the_department_hears_of_a_new_order(counter: Counter, person: Person) -> None:
    """Those who may do it, in the department and under it, and not whoever only sees it."""
    elsewhere = await counter.agenda.staff.department()
    under = await counter.agenda.staff.department(elsewhere)
    there = await holding(counter, department_id=elsewhere)
    below = await holding(counter, department_id=under)
    await holding(counter, VIEW, department_id=elsewhere)
    await holding(counter)  # Of another department.
    await holding(counter, scope=DataScope.ORGANIZATION)
    order = await counter.order(person, department_id=elsewhere)
    assert await told(counter, order["id"], "employee_services.order_opened") == {
        there.user_id,
        below.user_id,
    }
    [notice, _] = await told_about(counter.agenda.session, uuid.UUID(order["id"]))
    assert notice.link == f"/employee-services/orders/{order['id']}"
    assert notice.params == {"number": order["number"]}


async def test_where_nobody_there_can_do_it_the_whole_organizations_hear(
    counter: Counter, person: Person
) -> None:
    department = await counter.agenda.staff.department()
    await holding(counter)
    everywhere = await holding(counter, scope=DataScope.ORGANIZATION)
    order = await counter.order(person, department_id=department)
    assert await told(counter, order["id"], "employee_services.order_opened") == {
        everywhere.user_id
    }


async def test_nobody_is_told_to_do_what_they_asked_for(counter: Counter) -> None:
    """Their colleague is, and without one, whoever does it for the whole organization."""
    doing, elsewhere = [await counter.agenda.staff.department() for _ in range(2)]
    asking = await holding(counter, department_id=doing)
    service = await counter.service(department_id=doing)
    everywhere = await holding(counter, scope=DataScope.ORGANIZATION, department_id=elsewhere)
    order = await counter.order(asking, service)
    assert await told(counter, order["id"], "employee_services.order_opened") == {
        everywhere.user_id
    }
    with_rights_everywhere = await counter.order(everywhere, service)
    heard = await told(counter, with_rights_everywhere["id"], "employee_services.order_opened")
    assert heard == {asking.user_id}


async def test_the_only_one_who_can_do_it_is_not_told_of_their_own(counter: Counter) -> None:
    everywhere = await holding(counter, scope=DataScope.ORGANIZATION)
    order = await counter.order(everywhere)
    assert await told(counter, order["id"], "employee_services.order_opened") == set()


async def test_whoever_asked_hears_what_became_of_it(
    counter: Counter, person: Person, worker: Caller
) -> None:
    """About their request, where they read the rest. Never why."""
    service = await counter.service()
    for action, status in (("complete", "done"), ("decline", "declined")):
        order = await counter.order(person, service)
        await counter.done(worker, order, "start")
        started = await counter.get(f"/api/v1/service-orders/{order['id']}", worker)
        await counter.done(worker, started, action, note="Synthetic secret")
        request_id = order["generic_request_id"]
        kind = f"employee_services.order_{status}"
        assert await told(counter, request_id, kind) == {person.user_id}
        others = {"employee_services.order_done", "employee_services.order_declined"} - {kind}
        for other in others:
            assert await told(counter, request_id, other) == set()
        notices = await told_about(counter.agenda.session, uuid.UUID(request_id))
        [notice] = [each for each in notices if each.type_code == kind]
        assert notice.link == f"/requests/{request_id}"
        assert notice.params == {"number": order["number"]}
        for locale in SUPPORTED_LOCALES:
            for part in ("title", "body", "preview"):
                text = translate(f"notifications.{kind}.{part}", locale, notice.params)
                assert "Synthetic" not in text


async def test_an_order_that_was_taken_meanwhile_is_no_news(
    counter: Counter, person: Person, worker: Caller
) -> None:
    """The message is made after the order is opened, and somebody may be quicker."""
    await holding(counter)
    order = await counter.order(person)
    [opened] = [each for each in NOTIFICATION_TYPES if each.code.endswith("order_opened")]
    event = Event(
        id=uuid.uuid7(),
        type=ORDER_OPENED.name,
        occurred_at=counter.now,
        organization_id=counter.organization_id,
        aggregate_id=uuid.UUID(order["id"]),
        payload=OrderChanged(service_order_id=uuid.UUID(order["id"]), status=OrderStatus.OPEN),
        attempt=1,
    )
    assert await opened.describe(counter.agenda.session, event) is not None
    await counter.done(worker, order, "start")
    assert await opened.describe(counter.agenda.session, event) is None
