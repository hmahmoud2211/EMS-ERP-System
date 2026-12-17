"""How an approved request becomes an order (D-111): once, only while the module is on, and due some
days after the day of the approval."""

import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.modules.approvals.interface import GENERIC_REQUEST, InstanceChanged
from app.modules.approvals.tests.support import Person
from app.modules.employee_services.models import ServiceOrder
from app.modules.employee_services.services.opening import OrderOpener
from app.modules.employee_services.tests.support import Counter, Offered
from app.modules.settings.tests.configuration import switch_module
from app.shared.services.outbox import Event

NOON = datetime(2027, 3, 4, 10, tzinfo=UTC)


async def opened(
    counter: Counter, request_id: str, at: datetime = NOON, **values: object
) -> list[ServiceOrder]:
    """The orders of a request, after the outbox tells of its approval at that time."""
    payload = InstanceChanged.model_validate(
        {
            "workflow_instance_id": uuid.uuid7(),
            "entity_type": GENERIC_REQUEST,
            "entity_id": request_id,
            "requester_user_id": uuid.uuid7(),
            "status": "approved",
        }
        | values
    )
    event = Event(
        id=uuid.uuid7(),
        type="approvals.instance.approved",
        occurred_at=at,
        organization_id=counter.organization_id,
        aggregate_id=payload.workflow_instance_id,
        payload=payload,
        attempt=1,
    )
    session = counter.agenda.session
    await OrderOpener(counter.registry)(session, event)
    await session.commit()
    statement = select(ServiceOrder).where(ServiceOrder.generic_request_id == uuid.UUID(request_id))
    return list((await session.execute(statement)).scalars())


@pytest.fixture
async def service(counter: Counter) -> Offered:
    return await counter.service(target_days=3)


async def test_a_request_is_one_order_however_often_it_is_told(
    counter: Counter, person: Person, service: Offered
) -> None:
    request = await counter.sent(person, service.request_type_id)
    [first] = await opened(counter, request["id"])
    first_id = first.id
    [again] = await opened(counter, request["id"])
    assert again.id == first_id


@pytest.mark.parametrize(
    ("at", "due_on"),
    [
        (NOON, date(2027, 3, 7)),
        # Past midnight in Cairo.
        (datetime(2027, 3, 4, 22, 30, tzinfo=UTC), date(2027, 3, 8)),
    ],
)
async def test_the_day_it_is_due(
    counter: Counter, person: Person, service: Offered, at: datetime, due_on: date
) -> None:
    request = await counter.sent(person, service.request_type_id)
    [order] = await opened(counter, request["id"], at)
    assert order.due_on == due_on


@pytest.mark.parametrize(("days", "due_on"), [(0, date(2027, 3, 4)), (None, None)])
async def test_it_may_be_due_at_once_or_never(
    counter: Counter, person: Person, days: int | None, due_on: date | None
) -> None:
    service = await counter.service(target_days=days)
    request = await counter.sent(person, service.request_type_id)
    [order] = await opened(counter, request["id"])
    assert order.due_on == due_on


async def test_nothing_is_opened_for_a_service_no_longer_offered(
    counter: Counter, person: Person
) -> None:
    """Its request type may still be asked for; the request is then only approved."""
    service = await counter.service(active=False)
    request = await counter.sent(person, service.request_type_id)
    assert await opened(counter, request["id"]) == []


async def test_nothing_is_opened_while_the_module_is_off(
    counter: Counter, person: Person, service: Offered
) -> None:
    await switch_module(
        counter.agenda.session, counter.organization_id, "employee_services", enabled=False
    )
    request = await counter.sent(person, service.request_type_id)
    assert await opened(counter, request["id"]) == []


async def test_only_what_is_asked_for_with_a_form_is_an_order(
    counter: Counter, person: Person, service: Offered
) -> None:
    """Whatever else has the same id."""
    request = await counter.sent(person, service.request_type_id)
    assert await opened(counter, request["id"], entity_type="leave.request") == []
    assert await opened(counter, str(uuid.uuid7())) == []
    draft = await counter.drafted(person, service.request_type_id)
    assert await opened(counter, draft["id"]) == []  # Never sent, so it has no number.
    count = select(func.count()).select_from(ServiceOrder)
    assert (await counter.agenda.session.execute(count)).scalar_one() == 0
