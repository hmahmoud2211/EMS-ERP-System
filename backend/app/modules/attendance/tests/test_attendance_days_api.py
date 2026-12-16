"""What was worked, over the API (D-104): an employee's days, the board, the report, and counting
recorded days again."""

import uuid
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.permissions import RECORDS_MANAGE, VIEW
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import (
    ATTENDANCE_DAYS,
    BOARD,
    OWN_DAYS,
    REPORT,
    Timeclock,
)
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

RECALCULATE = f"{ATTENDANCE_DAYS}/actions/recalculate"


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(0))
    return person


@pytest.fixture
async def hr(workforce: Workforce) -> Caller:
    return workforce.caller(await workforce.person(), RECORDS_MANAGE, VIEW)


async def get(timeclock: Timeclock, caller: Caller, url: str, **params: Any) -> dict[str, Any]:
    response = await timeclock.client.get(url, headers=caller.headers, params=params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def period(first: int, last: int) -> dict[str, str]:
    return {"start_date": str(day(first)), "end_date": str(day(last))}


async def test_ones_own_days_and_an_employees(
    timeclock: Timeclock, person: Person, hr: Caller
) -> None:
    await timeclock.checked(person, "1 08:10", "1 16:00")
    own = await get(timeclock, timeclock.caller(person), OWN_DAYS, **period(0, 6))
    assert [each["date"] for each in own["days"]] == [str(day(number)) for number in range(7)]
    assert [each["attendance"] is None for each in own["days"]] == [True, False] + [True] * 5
    recorded = own["days"][1]
    assert (recorded["kind"], recorded["work"]["start_time"]) == ("working", "08:00")
    assert recorded["attendance"]["late_minutes"] == 10
    assert own["employee"]["id"] == str(person.employee_id)
    theirs = {"employee_id": str(person.employee_id)} | period(0, 6)
    assert await get(timeclock, hr, ATTENDANCE_DAYS, **theirs) == own


async def test_a_recorded_day_keeps_its_plan(
    timeclock: Timeclock, person: Person, workforce: Workforce
) -> None:
    """Another shift later on doesn't make anybody late afterwards."""
    await timeclock.checked(person, "0 08:00", "0 16:00")
    await workforce.given(person, await workforce.shift("06:00", "14:00"), day(0), day(1))
    recorded, planned = await timeclock.days(person, 0, 1)
    assert recorded["work"]["start_time"] == "08:00"
    assert recorded["attendance"]["late_minutes"] == 0
    assert planned["work"]["start_time"] == "06:00"


async def test_only_those_in_reach(
    timeclock: Timeclock, person: Person, workforce: Workforce, elsewhere: Workforce
) -> None:
    other, stranger = await workforce.person(), await elsewhere.person()
    reach = Reach(employee_ids=frozenset({person.employee_id}))
    manager = workforce.caller(
        await workforce.person(), VIEW, RECORDS_MANAGE, scope=DataScope.TEAM, reach=reach
    )
    for someone in (other, stranger):
        params = {"employee_id": str(someone.employee_id)} | period(0, 1)
        hidden = await timeclock.client.get(ATTENDANCE_DAYS, headers=manager.headers, params=params)
        assert error_code(hidden) == (404, "not_found")
        body = {"employee_ids": [str(person.employee_id), str(someone.employee_id)]} | period(0, 1)
        refused = await timeclock.post(RECALCULATE, manager, body)
        assert field_errors(refused) == {("employee_ids.1", "invalid_reference")}
    seen = await get(timeclock, manager, BOARD, date=str(day(0)))
    assert [item["employee"]["id"] for item in seen["items"]] == [str(person.employee_id)]
    seen = await get(timeclock, manager, REPORT, **period(0, 1))
    assert [item["employee"]["id"] for item in seen["items"]] == [str(person.employee_id)]


async def test_the_board_of_a_day(
    timeclock: Timeclock, person: Person, workforce: Workforce, hr: Caller
) -> None:
    await timeclock.checked(person, "0 08:10")
    board = await get(timeclock, hr, BOARD, date=str(day(0)))
    by_id = {item["employee"]["id"]: item["day"] for item in board["items"]}
    mine = by_id.pop(str(person.employee_id))
    assert (mine["attendance"]["status"], mine["attendance"]["late_minutes"]) == ("open", 10)
    assert len(by_id) == 2  # HR, and somebody who never came.
    assert [each["attendance"] for each in by_id.values()] == [None, None]
    first = await get(timeclock, hr, BOARD, date=str(day(0)), limit=2)
    cursor = first["page"]["next_cursor"]
    second = await get(timeclock, hr, BOARD, date=str(day(0)), limit=2, cursor=cursor)
    another_day = await timeclock.client.get(
        BOARD, headers=hr.headers, params={"date": str(day(1)), "limit": 2, "cursor": cursor}
    )
    assert error_code(another_day) == (400, "invalid_cursor")
    pages = [item["employee"]["id"] for page in (first, second) for item in page["items"]]
    assert sorted(pages) == sorted(item["employee"]["id"] for item in board["items"])
    name = next(
        item["employee"]["full_name_en"]
        for item in board["items"]
        if item["employee"]["id"] == str(person.employee_id)
    )
    found = await get(timeclock, hr, BOARD, date=str(day(0)), q=name)
    assert [item["employee"]["id"] for item in found["items"]] == [str(person.employee_id)]
    before = await get(timeclock, hr, BOARD, date="2020-01-01")
    assert before["items"] == []


async def test_the_report_adds_up(
    timeclock: Timeclock, person: Person, workforce: Workforce, hr: Caller
) -> None:
    await timeclock.checked(person, "0 08:10", "0 15:30")  # Late, and left early.
    await timeclock.checked(person, "1 08:00", "1 17:00")  # An hour more.
    await timeclock.checked(person, "2 08:05")  # Never checked out.
    await timeclock.checked(person, "5 10:00", "5 11:00")  # A day off.
    timeclock.now = at("4 23:00")
    report = await get(timeclock, hr, REPORT, **period(0, 6))
    [mine] = [item for item in report["items"] if item["employee"]["id"] == str(person.employee_id)]
    assert {name: value for name, value in mine.items() if name != "employee"} == {
        "planned_days": 5,
        "planned_minutes": 5 * 480,
        "attended_days": 4,
        "absent_days": 0,
        "leave_days": "0",
        "incomplete_days": 1,
        "unrecorded_days": 1,  # The Wednesday. The Thursday isn't over.
        "worked_minutes": 440 + 540 + 60,
        "late_days": 2,
        "late_minutes": 15,
        "early_leave_days": 1,
        "early_leave_minutes": 30,
        "extra_minutes": 60 + 60,
        "overtime_minutes": 0,
    }
    others = [item for item in report["items"] if item is not mine]
    assert {(item["planned_days"], item["worked_minutes"]) for item in others} == {(0, 0)}


@pytest.mark.parametrize(("url", "days"), [(OWN_DAYS, 92), (ATTENDANCE_DAYS, 92), (REPORT, 31)])
async def test_a_period_has_a_limit(
    timeclock: Timeclock, person: Person, hr: Caller, url: str, days: int
) -> None:
    caller = timeclock.caller(person) if url == OWN_DAYS else hr
    extra = {"employee_id": str(person.employee_id)} if url == ATTENDANCE_DAYS else {}
    await get(timeclock, caller, url, **period(0, days - 1), **extra)
    for last in (days, -1):
        refused = await timeclock.client.get(
            url, headers=caller.headers, params=period(0, last) | extra
        )
        assert field_errors(refused) == {("end_date", "out_of_range")}


async def test_counting_again_after_another_plan(
    timeclock: Timeclock, person: Person, workforce: Workforce, hr: Caller
) -> None:
    await timeclock.checked(person, "0 08:00", "0 16:00")
    await timeclock.checked(person, "1 08:00", "1 16:00")
    await workforce.given(person, await workforce.shift("07:00", "15:00"), day(0))
    body = {"employee_ids": [str(person.employee_id)]} | period(0, 6)
    answer = await timeclock.post(RECALCULATE, hr, body)
    assert (answer.status_code, answer.json()) == (200, {"changed_days": 1})
    assert await timeclock.came_to(person) == ("present", 480, 60, 0, 0)
    assert await timeclock.came_to(person, 1) == ("present", 480, 0, 0, 0)
    assert (await timeclock.post(RECALCULATE, hr, body)).json() == {"changed_days": 0}
    # A holiday that was declared late.
    await workforce.holiday(await workforce.work_calendar(is_default=True), day(1))
    assert (await timeclock.post(RECALCULATE, hr, body)).json() == {"changed_days": 1}
    assert await timeclock.came_to(person, 1) == ("present", 480, 0, 0, 480)
    # Another grace.
    await timeclock.settings(late_grace_minutes=60)
    assert (await timeclock.post(RECALCULATE, hr, body)).json() == {"changed_days": 1}
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)


async def test_counting_again_takes_a_day_back_from_the_absences(
    timeclock: Timeclock, person: Person, workforce: Workforce, hr: Caller
) -> None:
    """HR gives them the day off after all."""
    record = await _absent(timeclock, person)
    await workforce.given(person, None, day(0))
    body = {"employee_ids": [str(person.employee_id)]} | period(0, 0)
    assert (await timeclock.post(RECALCULATE, hr, body)).json() == {"changed_days": 1}
    assert await timeclock.came_to(person) == ("off", 0, 0, 0, 0)
    assert (await timeclock.record(person)).id == record


async def test_what_counting_again_takes(timeclock: Timeclock, person: Person, hr: Caller) -> None:
    mine = [str(person.employee_id)]
    for body, errors in (
        ({"employee_ids": mine} | period(0, 31), {("end_date", "out_of_range")}),
        ({"employee_ids": mine} | period(0, -1), {("end_date", "out_of_range")}),
        ({"employee_ids": []} | period(0, 1), {("employee_ids", "too_short")}),
        (
            {"employee_ids": [str(uuid.uuid7()) for _ in range(101)]} | period(0, 1),
            {("employee_ids", "too_long")},
        ),
    ):
        assert field_errors(await timeclock.post(RECALCULATE, hr, body)) == errors


async def _absent(timeclock: Timeclock, person: Person) -> uuid.UUID:
    """Recorded, as a correction with no stays leaves it."""
    entered = {
        "employee_id": str(person.employee_id),
        "work_date": str(day(0)),
        "stays": [],
        "reason": "Synthetic",
    }
    timeclock.now = at("3 10:00")
    caller = timeclock.workforce.caller(await timeclock.workforce.person(), RECORDS_MANAGE)
    response = await timeclock.post("/api/v1/attendance-entries", caller, entered)
    assert response.status_code == 201, response.text
    assert (await timeclock.came_to(person))[0] == "absent"
    return (await timeclock.record(person)).id
