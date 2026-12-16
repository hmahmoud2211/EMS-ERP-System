"""Attendance that HR enters, over the API (D-104): for somebody without a phone."""

import uuid
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.permissions import RECORDS_MANAGE, VIEW
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import CORRECTIONS, ENTRIES, Timeclock, stay
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


@pytest.fixture
async def person(workforce: Workforce, timeclock: Timeclock) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(-60))
    timeclock.now = at("3 10:00")
    return person


@pytest.fixture
async def hr(workforce: Workforce) -> Caller:
    return workforce.caller(await workforce.person(), RECORDS_MANAGE, VIEW)


def entry(person: Person, number: int = 0, *stays: dict[str, Any]) -> dict[str, Any]:
    return {
        "employee_id": str(person.employee_id),
        "work_date": str(day(number)),
        "stays": list(stays),
        "reason": "Synthetic reason",
    }


async def test_it_counts_at_once(timeclock: Timeclock, person: Person, hr: Caller) -> None:
    await timeclock.checked(person, "0 09:00", "0 12:00")
    timeclock.now = at("3 10:00")
    response = await timeclock.post(ENTRIES, hr, entry(person, 0, stay("0 08:00", "0 16:00")))
    assert response.status_code == 201, response.text
    made = response.json()
    assert response.headers["Location"].endswith(f"{CORRECTIONS}/{made['id']}")
    assert (made["number"], made["origin"], made["status"]) == (None, "entry", "approved")
    assert (made["decided_at"], made["approval"]) == ("2027-03-10T08:00:00Z", None)
    assert len(made["replaced_stays"]) == 1
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)
    # It may follow on what was entered before, or on a day that was corrected.
    again = await timeclock.post(ENTRIES, hr, entry(person, 0, stay("0 08:30", "0 16:00")))
    assert again.status_code == 201, again.text
    assert await timeclock.came_to(person) == ("present", 450, 30, 0, 0)
    # The employee sees who changed their day, and why.
    url = f"{CORRECTIONS}/{made['id']}"
    seen = await timeclock.client.get(url, headers=timeclock.caller(person).headers)
    assert seen.json()["reason"] == "Synthetic reason"


async def test_it_has_the_rules_of_a_correction(
    timeclock: Timeclock, person: Person, hr: Caller
) -> None:
    refused = await timeclock.post(ENTRIES, hr, entry(person, 0, stay("0 16:00", "0 08:00")))
    assert field_errors(refused) == {("stays.0.check_out_at", "out_of_range")}
    refused = await timeclock.post(ENTRIES, hr, entry(person, 3, stay("3 08:00", "3 09:00")))
    assert error_code(refused) == (409, "attendance.day_still_open")
    refused = await timeclock.post(ENTRIES, hr, entry(person, -1200))
    assert error_code(refused) == (409, "attendance.not_employed")
    await timeclock.checked(person, "1 02:00", "1 16:00")
    timeclock.now = at("3 10:00")
    refused = await timeclock.post(ENTRIES, hr, entry(person, 0, stay("0 20:00", "1 03:00")))
    assert error_code(refused) == (409, "attendance.stays_overlap")
    # There is no limit to how long ago.
    made = await timeclock.post(ENTRIES, hr, entry(person, -59, stay("-59 08:00", "-59 16:00")))
    assert made.status_code == 201, made.text


async def test_never_ones_own(timeclock: Timeclock, person: Person) -> None:
    """HR asks for a correction like anyone else."""
    caller = timeclock.workforce.caller(person, RECORDS_MANAGE)
    refused = await timeclock.post(ENTRIES, caller, entry(person, 0))
    assert error_code(refused) == (403, "attendance.own_attendance")


async def test_not_over_a_request_that_waits(
    timeclock: Timeclock, person: Person, hr: Caller
) -> None:
    approver = await timeclock.workforce.person()
    await timeclock.approved_by(approver)
    asked = {"work_date": str(day(0)), "stays": [], "reason": "Synthetic"}
    assert (await timeclock.post(CORRECTIONS, person, asked)).status_code == 201
    refused = await timeclock.post(ENTRIES, hr, entry(person, 0))
    assert error_code(refused) == (409, "attendance.request_open")
    await timeclock.decide(approver, "reject")
    assert (await timeclock.post(ENTRIES, hr, entry(person, 0))).status_code == 201


async def test_only_for_employees_in_reach(
    timeclock: Timeclock, person: Person, elsewhere: Workforce
) -> None:
    other, stranger = await timeclock.workforce.person(), await elsewhere.person()
    reach = Reach(employee_ids=frozenset({person.employee_id}))
    manager = timeclock.workforce.caller(
        await timeclock.workforce.person(), RECORDS_MANAGE, scope=DataScope.TEAM, reach=reach
    )
    assert (await timeclock.post(ENTRIES, manager, entry(person))).status_code == 201
    for someone in (other, stranger, Person(uuid.uuid7(), uuid.uuid7())):
        refused = await timeclock.post(ENTRIES, manager, entry(someone))
        assert field_errors(refused) == {("employee_id", "invalid_reference")}
