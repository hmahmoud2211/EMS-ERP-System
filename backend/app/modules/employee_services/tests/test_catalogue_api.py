"""The services employees can ask for (D-111)."""

import uuid

from app.modules.approvals.tests.requests import approved_through
from app.modules.approvals.tests.support import Person
from app.modules.employee_services.tests.support import OFFERED, SERVICES, Counter
from app.modules.organizations.interface import Department, RecordStatus
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_a_request_type_becomes_a_service(counter: Counter, hr: Caller) -> None:
    kind_id = await counter.kind()
    body = {
        "request_type_id": str(kind_id),
        "category": "it_support",
        "department_id": str(counter.department_id),
        "target_days": 2,
    }
    created = await counter.post(SERVICES, hr, body)
    assert created.status_code == 201, created.text
    service = created.json()
    assert created.headers["location"].endswith(f"/api/v1/employee-services/{service['id']}")
    assert service["request_type"]["id"] == str(kind_id)
    assert service["department"]["id"] == str(counter.department_id)
    assert (service["category"], service["target_days"]) == ("it_support", 2)
    assert service["active"] is True
    assert await counter.get(f"{SERVICES}/{service['id']}", hr) == service
    assert (await counter.get(SERVICES, hr))["items"] == [service]
    twice = await counter.post(SERVICES, hr, body)
    assert error_code(twice)[0] == 409
    assert field_errors(twice) == {("request_type_id", "not_unique")}


async def test_changing_a_service(counter: Counter, hr: Caller) -> None:
    service = await counter.service(target_days=5)
    url, other = f"{SERVICES}/{service.id}", await counter.agenda.staff.department()
    await counter.agenda.session.commit()
    body = {"version": 1, "department_id": str(other), "category": "other", "target_days": None}
    response = await counter.client.patch(url, headers=hr.headers, json=body)
    assert response.status_code == 200, response.text
    changed = response.json()
    assert changed["department"]["id"] == str(other)
    assert (changed["category"], changed["target_days"]) == ("other", None)
    assert changed["version"] == 2
    stale = await counter.client.patch(url, headers=hr.headers, json=body)
    assert error_code(stale) == (409, "version_conflict")


async def test_only_what_is_asked_for_with_a_form_is_a_service(
    counter: Counter, hr: Caller, person: Person
) -> None:
    """Leave is done once it is approved."""
    session, organization_id = counter.agenda.session, counter.organization_id
    leave = await approved_through(session, organization_id, "leave.request", person)
    for type_id in (leave, uuid.uuid7()):
        body = {
            "request_type_id": str(type_id),
            "category": "other",
            "department_id": str(counter.department_id),
        }
        refused = await counter.post(SERVICES, hr, body)
        assert field_errors(refused) == {("request_type_id", "invalid_reference")}


async def test_a_department_that_does_it_is_one_of_the_organizations_and_active(
    counter: Counter, hr: Caller
) -> None:
    session = counter.agenda.session
    closed_id = await counter.agenda.staff.department()
    closed = await session.get_one(Department, closed_id)
    closed.status = RecordStatus.INACTIVE
    await session.commit()
    kind_id, service = await counter.kind(), await counter.service()
    url = f"{SERVICES}/{service.id}"
    for department_id, code in (
        (closed_id, "inactive_reference"),
        (uuid.uuid7(), "invalid_reference"),
    ):
        body = {
            "request_type_id": str(kind_id),
            "category": "other",
            "department_id": str(department_id),
        }
        refused = await counter.post(SERVICES, hr, body)
        assert field_errors(refused) == {("department_id", code)}
        change = {"version": 1, "department_id": str(department_id)}
        refused = await counter.client.patch(url, headers=hr.headers, json=change)
        assert field_errors(refused) == {("department_id", code)}


async def test_a_service_whose_department_closed_can_still_be_changed(
    counter: Counter, hr: Caller
) -> None:
    session = counter.agenda.session
    department_id = await counter.agenda.staff.department()
    service = await counter.service(department_id=department_id)
    department = await session.get_one(Department, department_id)
    department.status = RecordStatus.INACTIVE
    await session.commit()
    body = {"version": 1, "department_id": str(department_id), "active": False}
    url = f"{SERVICES}/{service.id}"
    response = await counter.client.patch(url, headers=hr.headers, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["active"] is False


async def test_what_somebody_can_ask_for(counter: Counter, person: Person) -> None:
    """The services whose request type they can raise now, in its order. With no permission."""
    under = await counter.agenda.staff.department()
    second = await counter.service(request_type_id=await counter.kind(display_order=2))
    first = await counter.service(
        request_type_id=await counter.kind(display_order=1), target_days=4
    )
    await counter.service(active=False)
    await counter.service(request_type_id=await counter.kind(active=False))
    theirs = await counter.service(
        request_type_id=await counter.kind(display_order=3, department_id=under)
    )
    await counter.kind()  # Nobody's work.
    offered = (await counter.get(OFFERED, person))["items"]
    assert [each["id"] for each in offered] == [str(first.id), str(second.id)]
    assert (offered[0]["target_days"], offered[1]["target_days"]) == (4, None)
    there = await counter.agenda.person(department_id=under)
    assert [each["id"] for each in (await counter.get(OFFERED, there))["items"]] == [
        str(first.id),
        str(second.id),
        str(theirs.id),
    ]
