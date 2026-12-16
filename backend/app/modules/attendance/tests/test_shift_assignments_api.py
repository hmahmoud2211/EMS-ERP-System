"""Another shift, or a day off, for some days: `/shift-assignments` (D-103)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import SHIFT_ASSIGNMENTS, Workforce, day
from app.modules.employees.tests.api import set_status
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def give(
    client: httpx.AsyncClient,
    caller: Caller,
    shift_id: uuid.UUID | None,
    *people: Person,
    first: int = 0,
    last: int | None = None,
    **values: Any,
) -> httpx.Response:
    """For `day(first)`, or to `day(last)`."""
    body = {
        "employee_ids": [str(person.employee_id) for person in people],
        "shift_id": str(shift_id) if shift_id is not None else None,
        "starts_on": day(first).isoformat(),
        "ends_on": day(first if last is None else last).isoformat(),
    }
    return await client.post(SHIFT_ASSIGNMENTS, headers=caller.headers, json=body | values)


async def test_gives_a_shift_or_a_day_off(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, colleague = await workforce.people(2)
    night, plant = await workforce.shift("20:00", "08:00", code="NIGHT"), await workforce.location()
    given = await give(client, planner, night, person, colleague, last=2)
    assert given.status_code == 201, given.text
    items = given.json()["items"]
    assert [item["employee"]["id"] for item in items] == [
        str(each.employee_id) for each in (person, colleague)
    ]
    assert (items[0]["shift"]["code"], items[0]["work_mode"]) == ("NIGHT", "office")
    assert (items[0]["starts_on"], items[0]["ends_on"]) == (day(0).isoformat(), day(2).isoformat())
    assert items[0]["business_location"] is None

    terms: dict[str, Any] = {"work_mode": "site", "business_location_id": str(plant)}
    [at_site] = (await give(client, planner, night, person, first=5, **terms)).json()["items"]
    assert (at_site["work_mode"], at_site["business_location"]["id"]) == ("site", str(plant))
    [off] = (await give(client, planner, None, person, first=6)).json()["items"]
    assert (off["shift"], off["work_mode"], off["business_location"]) == (None, None, None)


async def test_the_latest_takes_the_place_of_the_one_before(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """On its days only. What is left of the other goes on as it was."""
    person, night = await workforce.person(), await workforce.shift("20:00", "08:00")
    plant = await workforce.location()
    await workforce.given(
        person, night, day(0), day(9), work_mode="site", business_location_id=plant
    )
    assert (await give(client, planner, None, person, first=4, last=5)).status_code == 201
    assert await workforce.shifts_of(person) == [
        (day(0), day(3), night),
        (day(4), day(5), None),
        (day(6), day(9), night),
    ]
    params = {"starts_on": day(6).isoformat()}
    listed = await client.get(SHIFT_ASSIGNMENTS, headers=planner.headers, params=params)
    [rest] = listed.json()["items"]
    assert (rest["work_mode"], rest["business_location"]["id"]) == ("site", str(plant))


async def test_a_shift_is_named_or_the_days_are_off(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """A request that forgets the shift isn't one for a day off."""
    person = await workforce.person()
    body = {
        "employee_ids": [str(person.employee_id)],
        "starts_on": day(0).isoformat(),
        "ends_on": day(0).isoformat(),
    }
    refused = await client.post(SHIFT_ASSIGNMENTS, headers=planner.headers, json=body)
    assert field_errors(refused) == {("shift_id", "required")}


async def test_nobody_is_anywhere_on_a_day_off(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, shift_id = await workforce.person(), await workforce.shift()
    plant = str(await workforce.location())
    both: dict[str, Any] = {"work_mode": "site", "business_location_id": plant}
    refused = await give(client, planner, None, person, **both)
    assert field_errors(refused) == {
        ("work_mode", "invalid_choice"),
        ("business_location_id", "invalid_choice"),
    }
    remote: dict[str, Any] = {"work_mode": "remote", "business_location_id": plant}
    refused = await give(client, planner, shift_id, person, **remote)
    assert field_errors(refused) == {("business_location_id", "invalid_choice")}


async def test_a_month_at_most(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, shift_id = await workforce.person(), await workforce.shift()
    for last in (31, -1):
        refused = await give(client, planner, shift_id, person, last=last)
        assert field_errors(refused) == {("ends_on", "out_of_range")}
        params = refused.json()["error"]["details"][0]["params"]
        assert params == {"min": day(0).isoformat(), "max": day(30).isoformat()}
    assert (await give(client, planner, shift_id, person, last=30)).status_code == 201


@pytest.mark.parametrize("field", ["shift_id", "business_location_id", "employee_ids.0"])
async def test_what_is_named_is_active(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce, field: str
) -> None:
    person = await workforce.person()
    if field == "employee_ids.0":
        await set_status(workforce.session, person.employee_id, "left", left_on=day(0))
    shift_id = await workforce.shift(status="inactive" if field == "shift_id" else "active")
    closed = field == "business_location_id"
    plant = await workforce.location(status="inactive" if closed else "active")
    refused = await give(client, planner, shift_id, person, business_location_id=str(plant))
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(field, "inactive_reference")}


async def test_deletes_one(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person = await workforce.person()
    url = f"{SHIFT_ASSIGNMENTS}/{await workforce.given(person, None, day(0))}"
    assert (await client.delete(url, headers=planner.headers)).status_code == 204
    assert await workforce.shifts_of(person) == []


async def test_filters(client: httpx.AsyncClient, planner: Caller, workforce: Workforce) -> None:
    person, colleague = await workforce.people(2)
    shift_id = await workforce.shift()
    off = await workforce.given(person, None, day(0))
    on = await workforce.given(colleague, shift_id, day(1), day(3))

    async def ids(**params: str) -> list[str]:
        response = await client.get(SHIFT_ASSIGNMENTS, headers=planner.headers, params=params)
        return [item["id"] for item in response.json()["items"]]

    assert await ids() == [str(on), str(off)]
    assert await ids(shift_id__isnull="true") == [str(off)]
    assert await ids(shift_id=str(shift_id)) == [str(on)]
    assert await ids(employee_id=str(person.employee_id)) == [str(off)]
    assert await ids(starts_on__lte=day(2).isoformat(), last_day__gte=day(2).isoformat()) == [
        str(on)
    ]
