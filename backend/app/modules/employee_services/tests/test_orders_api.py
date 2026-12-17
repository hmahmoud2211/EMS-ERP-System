"""Doing what employees ask for (D-111): who sees an order, takes it, and closes it, and what the
person who asked reads of it."""

import uuid
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.approvals.tests.requests import VALUES
from app.modules.approvals.tests.support import Person
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.permissions import FULFIL, VIEW
from app.modules.employee_services.tests.support import ORDERS, OWN_ORDERS, Counter
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def count(counter: Counter) -> int:
    statement = select(func.count()).select_from(ServiceOrder)
    return (await counter.agenda.session.execute(statement)).scalar_one()


async def test_an_approved_request_is_an_order_for_the_department(
    counter: Counter, person: Person, worker: Caller
) -> None:
    approver = await counter.agenda.person()
    service = await counter.service(approver, category="equipment")
    request = await counter.sent(person, service.request_type_id)
    await counter.follow()
    assert (await counter.get(ORDERS, worker))["items"] == []  # Nobody approved it yet.
    await counter.decide(approver)
    await counter.follow()
    [listed] = (await counter.get(ORDERS, worker))["items"]
    assert listed["number"] == request["number"]
    assert listed["status"] == "open"
    assert listed["requester"]["id"] == str(person.user_id)
    assert listed["service"]["category"] == "equipment"
    assert listed["service"]["request_type"]["id"] == str(service.request_type_id)
    assert listed["department"]["id"] == str(counter.department_id)
    assert (listed["assignee"], listed["due_on"], listed["closed_at"]) == (None, None, None)
    order = await counter.get(f"{ORDERS}/{listed['id']}", worker)
    assert order["request"]["values"] == VALUES
    assert order["can_fulfil"] is True


async def test_a_request_that_was_not_approved_is_nobodys_work(
    counter: Counter, person: Person
) -> None:
    approver = await counter.agenda.person()
    service = await counter.service(approver)
    await counter.sent(person, service.request_type_id)
    await counter.decide(approver, "reject")
    await counter.follow()
    assert await count(counter) == 0


async def test_only_a_service_is_somebodys_work(counter: Counter, person: Person) -> None:
    """Nor is one that was switched off."""
    kind_id = await counter.kind()
    stopped = await counter.service(active=False)
    for type_id in (kind_id, stopped.request_type_id):
        await counter.sent(person, type_id)
    await counter.follow()
    assert await count(counter) == 0


async def test_the_days_count_from_the_day_of_the_approval(
    counter: Counter, person: Person
) -> None:
    order = await counter.order(person, target_days=3)
    approved = await counter.stored(order)
    waited = approved.due_on - approved.created_at.date() if approved.due_on else None
    assert waited is not None
    assert waited.days in {3, 4}  # In Cairo it may be the next day already.


async def test_it_stays_with_the_department_that_had_it(
    counter: Counter, person: Person, worker: Caller
) -> None:
    service = await counter.service()
    order = await counter.order(person, service)
    session, other = counter.agenda.session, await counter.agenda.staff.department()
    (await session.get_one(EmployeeService, service.id)).department_id = other
    await session.commit()
    assert (await counter.done(worker, order, "start"))["department"]["id"] == str(
        counter.department_id
    )


async def test_a_department_sees_its_own_and_those_under_it(
    counter: Counter, person: Person, worker: Caller, hr: Caller
) -> None:
    under = await counter.agenda.staff.department()
    above = await counter.order(person)
    below = await counter.order(person, department_id=under)
    seen = {each["id"] for each in (await counter.get(ORDERS, worker))["items"]}
    assert seen == {above["id"], below["id"]}
    narrow = await counter.worker(under)
    [only] = (await counter.get(ORDERS, narrow))["items"]
    assert only["id"] == below["id"]
    hidden = await counter.client.get(f"{ORDERS}/{above['id']}", headers=narrow.headers)
    assert error_code(hidden) == (404, "not_found")
    for action, body in (("start", {}), ("complete", {}), ("decline", {"note": "No"})):
        refused = await counter.act(narrow, above, action, **body)
        assert error_code(refused) == (404, "not_found")
    assert len((await counter.get(ORDERS, hr))["items"]) == 2


async def test_taking_an_order_and_taking_it_over(
    counter: Counter, person: Person, worker: Caller
) -> None:
    order = await counter.order(person)
    taken = await counter.done(worker, order, "start")
    assert (taken["status"], taken["assignee"]["id"]) == ("in_progress", str(worker.user_id))
    again = await counter.act(worker, taken, "start")
    assert error_code(again) == (409, "invalid_state_transition")
    colleague = await counter.worker()
    over = await counter.done(colleague, taken, "start")
    assert (over["status"], over["assignee"]["id"]) == ("in_progress", str(colleague.user_id))


async def test_what_is_done_reaches_whoever_asked(
    counter: Counter, person: Person, worker: Caller
) -> None:
    order = await counter.order(person)
    letter = await counter.upload(worker)
    done = await counter.done(worker, order, "complete", note=" At the desk ", file_ids=[letter])
    assert (done["status"], done["note"], done["can_fulfil"]) == ("done", "At the desk", False)
    assert done["assignee"]["id"] == str(worker.user_id)
    assert done["closed_at"] == counter.now.isoformat().replace("+00:00", "Z")
    own = await counter.get(f"{OWN_ORDERS}/{order['id']}", person)
    assert (own["status"], own["note"]) == ("done", "At the desk")
    assert [each["id"] for each in own["files"]] == [letter]
    assert "requester" not in own
    for action, body in (("start", {}), ("complete", {}), ("decline", {"note": "No"})):
        refused = await counter.act(worker, done, action, **body)
        assert error_code(refused) == (409, "invalid_state_transition")


async def test_declining_says_why(counter: Counter, person: Person, worker: Caller) -> None:
    order = await counter.order(person)
    silent = await counter.act(worker, order, "decline")
    assert field_errors(silent) == {("note", "required")}
    declined = await counter.done(worker, order, "decline", note="None are left")
    assert declined["status"] == "declined"
    own = await counter.get(f"{OWN_ORDERS}/{order['id']}", person)
    assert own["note"] == "None are left"


@pytest.mark.parametrize("action", ["start", "complete", "decline"])
async def test_nobody_does_what_they_asked_for_themselves(
    counter: Counter, worker: Caller, hr: Caller, action: str
) -> None:
    service = await counter.service()
    order = await counter.order(Person(worker.user_id, uuid.uuid7()), service)
    body = {"note": "Synthetic"} if action == "decline" else {}
    refused = await counter.act(worker, order, action, **body)
    assert error_code(refused) == (403, "employee_services.own_order")
    assert (await counter.get(f"{ORDERS}/{order['id']}", worker))["can_fulfil"] is False
    assert (await counter.get(f"{ORDERS}/{order['id']}", hr))["can_fulfil"] is True
    await counter.done(hr, order, action, **body)


async def test_an_order_that_changed_meanwhile(
    counter: Counter, person: Person, worker: Caller
) -> None:
    order = await counter.order(person)
    await counter.done(worker, order, "start")
    for action, body in (("start", {}), ("complete", {}), ("decline", {"note": "No"})):
        stale = await counter.act(await counter.worker(), order, action, **body)
        assert error_code(stale) == (409, "version_conflict")


async def test_seeing_an_order_is_not_doing_it(counter: Counter, person: Person) -> None:
    order = await counter.order(person)
    viewer = await counter.agenda.person()
    caller = counter.agenda.caller(viewer, VIEW)
    assert (await counter.get(f"{ORDERS}/{order['id']}", caller))["can_fulfil"] is False
    counter.agenda.caller(viewer, FULFIL, scope=DataScope.DEPARTMENT, reach=Reach())
    assert (await counter.get(f"{ORDERS}/{order['id']}", caller))["can_fulfil"] is False
    refused = await counter.act(caller, order, "start")
    assert error_code(refused) == (404, "not_found")


async def test_only_one_s_own_uploads_come_with_it(
    counter: Counter, person: Person, worker: Caller
) -> None:
    order = await counter.order(person)
    theirs = await counter.upload(person)
    other = await counter.upload(worker, "approvals.attachment")
    for file_id in (theirs, other):
        refused = await counter.act(worker, order, "complete", file_ids=[file_id])
        assert field_errors(refused) == {("file_ids", "invalid_reference")}


async def test_what_is_one_s_own(counter: Counter, person: Person, hr: Caller) -> None:
    """Newest first, with no permission, and nobody else's: not even for whoever sees them all."""
    first, second = [await counter.order(person) for _ in range(2)]
    own = (await counter.get(OWN_ORDERS, person))["items"]
    assert [each["id"] for each in own] == [second["id"], first["id"]]
    assert (await counter.get(OWN_ORDERS, hr))["items"] == []
    hidden = await counter.client.get(f"{OWN_ORDERS}/{first['id']}", headers=hr.headers)
    assert error_code(hidden) == (404, "not_found")


async def filtered(counter: Counter, caller: Caller, **params: Any) -> list[str]:
    return [each["id"] for each in (await counter.get(ORDERS, caller, **params))["items"]]


async def test_the_queue_is_in_the_order_it_came_and_filtered(
    counter: Counter, person: Person, worker: Caller
) -> None:
    letters = await counter.service(target_days=2)
    first = await counter.order(person, letters)
    second = await counter.order(person, category="equipment")
    await counter.done(worker, second, "start")
    assert await filtered(counter, worker) == [first["id"], second["id"]]
    assert await filtered(counter, worker, status="open") == [first["id"]]
    assert await filtered(counter, worker, employee_service_id=str(letters.id)) == [first["id"]]
    assert await filtered(counter, worker, assignee_user_id=str(worker.user_id)) == [second["id"]]
    assert await filtered(counter, worker, q=second["number"]) == [second["id"]]
    assert await filtered(counter, worker, due_on__lt="2000-01-01") == []
