"""Who works which schedule, from when to when: `/schedule-assignments` (D-103)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import ROTA, SCHEDULE_ASSIGNMENTS, Workforce, day
from app.modules.employees.tests.api import set_status
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def assign(
    client: httpx.AsyncClient,
    caller: Caller,
    schedule_id: uuid.UUID,
    *people: Person,
    first: int = 0,
    last: int | None = None,
    **values: Any,
) -> httpx.Response:
    """From `day(first)` on, or to `day(last)`."""
    body = {
        "employee_ids": [str(person.employee_id) for person in people],
        "work_schedule_id": str(schedule_id),
        "starts_on": day(first).isoformat(),
        "ends_on": day(last).isoformat() if last is not None else None,
    }
    return await client.post(SCHEDULE_ASSIGNMENTS, headers=caller.headers, json=body | values)


async def change(
    client: httpx.AsyncClient, caller: Caller, assignment_id: uuid.UUID, **changes: Any
) -> httpx.Response:
    return await client.patch(
        f"{SCHEDULE_ASSIGNMENTS}/{assignment_id}",
        headers=caller.headers,
        json={"version": 1} | changes,
    )


async def test_several_people_get_a_schedule_at_once(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    people = await workforce.people(3)
    people.reverse()
    rota, plant = await workforce.rota(code="ROTA"), await workforce.location(code="PLANT")
    terms: dict[str, Any] = {"cycle_offset": 2, "business_location_id": str(plant)}
    given = await assign(client, planner, rota, *people, people[0], **terms)
    assert given.status_code == 201, given.text
    items = given.json()["items"]
    # In the order they were named, and each of them once.
    assert [item["employee"]["id"] for item in items] == [str(p.employee_id) for p in people]
    first = items[0]
    assert (first["starts_on"], first["ends_on"]) == (day(0).isoformat(), None)
    assert (first["work_schedule"]["code"], first["cycle_offset"]) == ("ROTA", 2)
    assert (first["business_location"]["code"], first["version"]) == ("PLANT", 1)
    for person in people:
        assert await workforce.schedules_of(person) == [(day(0), None, rota)]


async def test_a_new_schedule_ends_the_one_before(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, colleague = await workforce.people(2)
    old, new = await workforce.week(), await workforce.week()
    await workforce.assigned(person, old, day(0))
    await workforce.assigned(colleague, old, day(0))
    assert (await assign(client, planner, new, person, first=10)).status_code == 201
    assert await workforce.schedules_of(person) == [(day(0), day(9), old), (day(10), None, new)]
    assert await workforce.schedules_of(colleague) == [(day(0), None, old)]


async def test_one_for_some_days_interrupts_the_one_before(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """It goes on afterwards, with the same crew and place as it had."""
    person, rota, week = await workforce.person(), await workforce.rota(), await workforce.week()
    plant = await workforce.location()
    await workforce.assigned(person, rota, day(0), cycle_offset=4, business_location_id=plant)
    assert (await assign(client, planner, week, person, first=10, last=19)).status_code == 201
    assert await workforce.schedules_of(person) == [
        (day(0), day(9), rota),
        (day(10), day(19), week),
        (day(20), None, rota),
    ]
    params = {"employee_id": str(person.employee_id), "starts_on": day(20).isoformat()}
    listed = await client.get(SCHEDULE_ASSIGNMENTS, headers=planner.headers, params=params)
    [rest] = listed.json()["items"]
    assert (rest["cycle_offset"], rest["business_location"]["id"]) == (4, str(plant))


@pytest.mark.parametrize(
    ("first", "last", "left"),
    [
        # Those days exactly, more than them, and their start, their end, and all but both.
        (10, 19, []),
        (5, 25, []),
        (10, 12, [(13, 19)]),
        (5, 10, [(11, 19)]),
        (18, 19, [(10, 17)]),
        (19, 30, [(10, 18)]),
        (11, 18, [(10, 10), (19, 19)]),
        # And days next to them.
        (5, 9, [(10, 19)]),
        (20, 30, [(10, 19)]),
    ],
)
async def test_only_the_days_given_change(
    client: httpx.AsyncClient,
    planner: Caller,
    workforce: Workforce,
    first: int,
    last: int,
    left: list[tuple[int, int]],
) -> None:
    person = await workforce.person()
    old, new = await workforce.week(), await workforce.week()
    await workforce.assigned(person, old, day(10), day(19))
    assert (await assign(client, planner, new, person, first=first, last=last)).status_code == 201
    expected = [(day(start), day(end), old) for start, end in left]
    expected.append((day(first), day(last), new))
    assert await workforce.schedules_of(person) == sorted(expected, key=lambda each: each[0])


async def test_for_good_never_ends_what_is_planned_for_later(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Nothing happens to anybody: the planner is told whose it is."""
    free, planned_for = await workforce.people(2)
    old, later, new = [await workforce.week() for _ in range(3)]
    await workforce.assigned(planned_for, old, day(0), day(29))
    await workforce.assigned(planned_for, later, day(30))
    refused = await assign(client, planner, new, free, planned_for, first=10)
    assert error_code(refused) == (409, "attendance.later_assignment")
    assert field_errors(refused) == {("employee_ids.1", "not_unique")}
    assert await workforce.schedules_of(free) == []
    assert len(await workforce.schedules_of(planned_for)) == 2

    until = await assign(client, planner, new, free, planned_for, first=10, last=29)
    assert until.status_code == 201
    assert await workforce.schedules_of(planned_for) == [
        (day(0), day(9), old),
        (day(10), day(29), new),
        (day(30), None, later),
    ]
    # From the day the later one begins, it takes its place.
    assert (await assign(client, planner, old, planned_for, first=30)).status_code == 201
    assert (await workforce.schedules_of(planned_for))[-1] == (day(30), None, old)


async def test_everyone_is_still_employed_or_nobody_gets_it(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    working, suspended, former = await workforce.people(3)
    await set_status(workforce.session, suspended.employee_id, "suspended")
    await set_status(workforce.session, former.employee_id, "left", left_on=day(0))
    week = await workforce.week()
    refused = await assign(client, planner, week, working, former)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("employee_ids.1", "inactive_reference")}
    assert await workforce.schedules_of(working) == []
    assert (await assign(client, planner, week, working, suspended)).status_code == 201


async def test_the_schedule_and_the_location_are_active(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person = await workforce.person()
    retired = await workforce.week(status="inactive")
    closed = str(await workforce.location(status="inactive"))
    refused = await assign(client, planner, retired, person, business_location_id=closed)
    assert field_errors(refused) == {
        ("work_schedule_id", "inactive_reference"),
        ("business_location_id", "inactive_reference"),
    }


async def test_a_crew_is_within_the_cycle(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """A week is the same for everybody."""
    person, rota, week = await workforce.person(), await workforce.rota(), await workforce.week()
    for schedule, offset, latest in ((rota, ROTA, ROTA - 1), (week, 1, 0)):
        refused = await assign(client, planner, schedule, person, cycle_offset=offset)
        assert field_errors(refused) == {("cycle_offset", "out_of_range")}
        assert refused.json()["error"]["details"][0]["params"] == {"max": latest}
    given = await assign(client, planner, rota, person, cycle_offset=ROTA - 1)
    assert given.status_code == 201


@pytest.mark.parametrize(
    ("values", "field"),
    [
        ({"ends_on": day(-1).isoformat()}, "ends_on"),
        ({"starts_on": "0001-01-01"}, "starts_on"),
        ({"ends_on": "9999-12-31"}, "ends_on"),
        ({"cycle_offset": -1}, "cycle_offset"),
        ({"employee_ids": []}, "employee_ids"),
        ({"employee_ids": [str(uuid.uuid7()) for _ in range(201)]}, "employee_ids"),
    ],
)
async def test_refuses_what_is_out_of_bounds(
    client: httpx.AsyncClient,
    planner: Caller,
    workforce: Workforce,
    values: dict[str, Any],
    field: str,
) -> None:
    person, week = await workforce.person(), await workforce.week()
    refused = await assign(client, planner, week, person, **values)
    assert error_code(refused) == (422, "validation_error")
    assert {name for name, _ in field_errors(refused)} == {field}


async def test_ends_one(client: httpx.AsyncClient, planner: Caller, workforce: Workforce) -> None:
    person, week = await workforce.person(), await workforce.week()
    assignment = await workforce.assigned(person, week, day(0))
    ended = await change(client, planner, assignment, ends_on=day(9).isoformat())
    assert ended.status_code == 200, ended.text
    assert (ended.json()["ends_on"], ended.json()["version"]) == (day(9).isoformat(), 2)
    stale = await change(client, planner, assignment, ends_on=None)
    assert error_code(stale) == (409, "version_conflict")


async def test_a_correction_never_moves_another_one(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, week = await workforce.person(), await workforce.week()
    first = await workforce.assigned(person, week, day(0), day(9))
    second = await workforce.assigned(person, week, day(10), day(19))
    for assignment, changes in (
        (first, {"ends_on": day(10).isoformat()}),
        (first, {"ends_on": None}),
        (second, {"starts_on": day(9).isoformat()}),
    ):
        refused = await change(client, planner, assignment, **changes)
        assert error_code(refused) == (409, "attendance.assignment_overlap")
    refused = await change(client, planner, second, starts_on=day(20).isoformat())
    assert field_errors(refused) == {("ends_on", "out_of_range")}
    moved = await change(client, planner, second, starts_on=day(12).isoformat(), ends_on=None)
    assert moved.status_code == 200
    assert [each[:2] for each in await workforce.schedules_of(person)] == [
        (day(0), day(9)),
        (day(12), None),
    ]


async def test_corrects_the_crew_and_the_place(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, rota = await workforce.person(), await workforce.rota()
    plant, closed = await workforce.location(), await workforce.location(status="inactive")
    assignment = await workforce.assigned(person, rota, day(0))
    refused = await change(client, planner, assignment, cycle_offset=ROTA)
    assert field_errors(refused) == {("cycle_offset", "out_of_range")}
    refused = await change(client, planner, assignment, business_location_id=str(closed))
    assert field_errors(refused) == {("business_location_id", "inactive_reference")}
    terms: dict[str, Any] = {"cycle_offset": 4, "business_location_id": str(plant)}
    changed = (await change(client, planner, assignment, **terms)).json()
    assert (changed["cycle_offset"], changed["business_location"]["id"]) == (4, str(plant))


async def test_a_location_closed_since_may_stay(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, week = await workforce.person(), await workforce.week()
    closed = await workforce.location(status="inactive")
    assignment = await workforce.assigned(person, week, day(0), business_location_id=closed)
    terms: dict[str, Any] = {"ends_on": day(9).isoformat(), "business_location_id": str(closed)}
    assert (await change(client, planner, assignment, **terms)).status_code == 200


async def test_deletes_one(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, week = await workforce.person(), await workforce.week()
    url = f"{SCHEDULE_ASSIGNMENTS}/{await workforce.assigned(person, week, day(0))}"
    assert (await client.delete(url, headers=planner.headers)).status_code == 204
    assert await workforce.schedules_of(person) == []
    again = await client.delete(url, headers=planner.headers)
    assert error_code(again) == (404, "not_found")


async def test_lists_who_has_one_on_a_day(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    ended, current = await workforce.people(2)
    week, rota = await workforce.week(), await workforce.rota()
    plant = await workforce.location()
    old = await workforce.assigned(ended, week, day(0), day(9))
    on = await workforce.assigned(current, rota, day(5), business_location_id=plant)

    async def ids(**params: str) -> list[str]:
        response = await client.get(SCHEDULE_ASSIGNMENTS, headers=planner.headers, params=params)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]

    async def on_day(number: int) -> list[str]:
        on_it = day(number).isoformat()
        return await ids(starts_on__lte=on_it, last_day__gte=on_it)

    assert await ids() == [str(on), str(old)]
    assert await on_day(4) == [str(old)]
    assert await on_day(9) == [str(on), str(old)]
    assert await on_day(10) == [str(on)]
    assert await ids(work_schedule_id=str(week)) == [str(old)]
    assert await ids(business_location_id=str(plant)) == [str(on)]
    assert await ids(business_location_id__isnull="true") == [str(old)]
    assert await ids(employee_id=str(ended.employee_id)) == [str(old)]
