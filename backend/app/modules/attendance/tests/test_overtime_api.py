"""Overtime, over the API, with the real approval engine (D-104). Everybody works 08:00 to 16:00 in
Cairo, Sunday to Thursday. No rate is kept anywhere."""

import uuid
from typing import Any, Final

import pytest

from app.modules.approvals.tests.support import Person, approval_of
from app.modules.attendance.models import OVERTIME
from app.modules.attendance.permissions import VIEW
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import OVERTIME_REQUESTS, Timeclock
from tests.support.api import error_code, field_errors

OWN: Final = "/api/v1/me/overtime-requests"


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(-60))
    return person


@pytest.fixture
async def approver(timeclock: Timeclock) -> Person:
    approver = await timeclock.workforce.person()
    await timeclock.approved_by(approver, entity_type=OVERTIME)
    return approver


def asking(number: int, minutes: int, **values: Any) -> dict[str, Any]:
    body = {"work_date": str(day(number)), "minutes": minutes, "reason": "Synthetic reason"}
    return body | values


async def asked(timeclock: Timeclock, person: Person, number: int, minutes: int) -> dict[str, Any]:
    response = await timeclock.post(OVERTIME_REQUESTS, person, asking(number, minutes))
    assert response.status_code == 201, response.text
    request: dict[str, Any] = response.json()
    assert response.headers["Location"].endswith(f"{OVERTIME_REQUESTS}/{request['id']}")
    return request


async def overtime_of(timeclock: Timeclock, person: Person, number: int = 0) -> tuple[int, int]:
    """Worked beyond the plan, and how much of it counts as overtime."""
    [found] = await timeclock.days(person, number)
    return found["attendance"]["extra_minutes"], found["attendance"]["overtime_minutes"]


async def test_it_counts_as_far_as_it_is_worked(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    request = await asked(timeclock, person, 0, 120)
    assert (request["number"], request["status"]) == ("OVT-2027-00001", "in_review")
    assert request["day"]["work"]["end_time"] == "16:00"
    await timeclock.checked(person, "0 08:00", "0 17:30")
    assert await overtime_of(timeclock, person) == (90, 0)
    assert (await timeclock.decide(approver)).status_code == 200
    assert await overtime_of(timeclock, person) == (90, 90)
    # Back for another hour: what was approved is all that counts.
    await timeclock.checked(person, "0 19:00", "0 20:00")
    assert await overtime_of(timeclock, person) == (150, 120)


async def test_once_a_day_is_closed_no_more_than_was_worked(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await timeclock.checked(person, "0 08:00", "0 18:00")
    # While it is open, more may still come.
    request = await asked(timeclock, person, 0, 600)
    await timeclock.decide(approver, "reject")
    (await timeclock.record(person)).closed_at = at("2 10:00")
    await timeclock.workforce.session.commit()
    timeclock.now = at("2 10:00")
    refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(0, 121))
    assert field_errors(refused) == {("minutes", "out_of_range")}
    assert refused.json()["error"]["details"][0]["params"] == {"max": 120}
    request = await asked(timeclock, person, 0, 100)
    await timeclock.decide(approver)
    assert await overtime_of(timeclock, person) == (120, 100)
    # The rest of it may follow, and nothing beyond.
    refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(0, 21))
    assert field_errors(refused) == {("minutes", "out_of_range")}
    await asked(timeclock, person, 0, 20)
    await timeclock.decide(approver)
    assert await overtime_of(timeclock, person) == (120, 120)
    assert request["number"] == "OVT-2027-00002"


async def test_a_day_off_is_worked_beyond_the_plan(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    request = await asked(timeclock, person, 5, 240)
    approval = await approval_of(timeclock.workforce.session, uuid.UUID(request["id"]))
    assert (approval.facts["minutes"], approval.facts["day_kind"]) == ("240", "day_off")
    await timeclock.decide(approver)
    await timeclock.checked(person, "5 09:00", "5 13:00")
    assert await overtime_of(timeclock, person, 5) == (240, 240)


async def test_which_days(timeclock: Timeclock, person: Person, approver: Person) -> None:
    timeclock.now = at("3 10:00")
    for number in (-29, 35):
        refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(number, 60))
        assert field_errors(refused) == {("work_date", "out_of_range")}
    for number in (-28, 34):
        await asked(timeclock, person, number, 60)
    refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(34, 60))
    assert error_code(refused) == (409, "attendance.request_open")
    for minutes in (0, 1441):
        refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(4, minutes))
        assert field_errors(refused) == {("minutes", "out_of_range")}


async def test_a_day_they_are_not_employed(timeclock: Timeclock, approver: Person) -> None:
    person = await timeclock.workforce.person()
    await timeclock.settings(correction_days=366)
    timeclock.now = at("-420 10:00")
    refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(-430, 60))
    assert error_code(refused) == (409, "attendance.not_employed")


async def test_returned_and_asked_for_again(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    request = await asked(timeclock, person, 0, 300)
    await timeclock.decide(approver, "return")
    url = f"{OVERTIME_REQUESTS}/{request['id']}"
    headers = timeclock.caller(person).headers
    returned = (await timeclock.client.get(url, headers=headers)).json()
    assert (returned["status"], returned["decided_at"]) == ("returned", None)
    body = {"version": returned["version"], "minutes": 60, "reason": "Less"}
    stale = await timeclock.post(
        f"{url}/actions/resubmit", person, body | {"version": request["version"]}
    )
    assert error_code(stale) == (409, "version_conflict")
    again = await timeclock.post(f"{url}/actions/resubmit", person, body)
    assert again.status_code == 200, again.text
    assert (again.json()["status"], again.json()["minutes"]) == ("in_review", 60)
    approval = await approval_of(timeclock.workforce.session, uuid.UUID(request["id"]))
    assert approval.facts["minutes"] == "60"
    cancel = {"version": again.json()["version"], "comment": "Synthetic"}
    refused = await timeclock.post(f"{url}/actions/cancel", approver, cancel)
    assert error_code(refused) == (403, "permission_denied")
    cancelled = await timeclock.post(f"{url}/actions/cancel", person, cancel)
    assert cancelled.json()["status"] == "cancelled"


async def test_without_anybody_to_decide(timeclock: Timeclock, person: Person) -> None:
    """A request type for corrections isn't one for overtime."""
    await timeclock.approved_by(person)
    refused = await timeclock.post(OVERTIME_REQUESTS, person, asking(0, 60))
    assert error_code(refused) == (409, "attendance.approval_unavailable")


async def test_the_lists(
    timeclock: Timeclock, person: Person, approver: Person, workforce: Workforce
) -> None:
    colleague = await workforce.person()
    mine = [await asked(timeclock, person, number, 60) for number in (0, 2)]
    theirs = await asked(timeclock, colleague, 1, 60)

    own = await timeclock.client.get(OWN, headers=timeclock.caller(person).headers)
    assert [item["id"] for item in own.json()["items"]] == [mine[1]["id"], mine[0]["id"]]
    hr = workforce.caller(await workforce.person(), VIEW)
    params = {"employee_id": str(colleague.employee_id), "status": "in_review"}
    found = await timeclock.client.get(OVERTIME_REQUESTS, headers=hr.headers, params=params)
    [item] = found.json()["items"]
    assert (item["id"], item["minutes"]) == (theirs["id"], 60)
    assert "approval" not in item
    url = f"{OVERTIME_REQUESTS}/{theirs['id']}"
    hidden = await timeclock.client.get(url, headers=timeclock.caller(person).headers)
    assert error_code(hidden) == (404, "not_found")
