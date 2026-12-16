"""Shifts over HTTP: hours on one day, which every schedule that has them shares (D-103)."""

from typing import Any

import httpx
import pytest

from app.modules.attendance.tests.support import SCHEDULES, SHIFTS, Workforce
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def create(client: httpx.AsyncClient, caller: Caller, **body: Any) -> httpx.Response:
    values = {"code": "day", "name_en": "Synthetic day", "start_time": "08:00", "end_time": "16:30"}
    return await client.post(SHIFTS, headers=caller.headers, json=values | body)


async def change(
    client: httpx.AsyncClient, caller: Caller, shift_id: Any, version: int = 1, **changes: Any
) -> httpx.Response:
    return await client.patch(
        f"{SHIFTS}/{shift_id}", headers=caller.headers, json={"version": version} | changes
    )


@pytest.mark.parametrize(
    ("start", "end", "minutes", "next_day"),
    [
        ("08:00", "16:30", 510, False),
        ("20:00", "08:00", 720, True),
        # Around the clock, on call.
        ("08:00", "08:00", 1440, True),
        ("16:00", "00:00", 480, True),
    ],
)
async def test_says_how_long_it_is_and_when_it_ends(
    client: httpx.AsyncClient, planner: Caller, start: str, end: str, minutes: int, next_day: bool
) -> None:
    created = await create(client, planner, start_time=start, end_time=end, break_minutes=30)
    assert created.status_code == 201, created.text
    shift = created.json()
    assert created.headers["Location"].endswith(f"{SHIFTS}/{shift['id']}")
    assert (shift["code"], shift["status"], shift["version"]) == ("DAY", "active", 1)
    assert (shift["start_time"], shift["end_time"], shift["break_minutes"]) == (start, end, 30)
    assert (shift["duration_minutes"], shift["ends_next_day"]) == (minutes, next_day)
    read = await client.get(f"{SHIFTS}/{shift['id']}", headers=planner.headers)
    assert read.json() == shift


async def test_the_break_is_shorter_than_the_shift(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    refused = await create(client, planner, end_time="09:00", break_minutes=60)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("break_minutes", "out_of_range")}
    assert refused.json()["error"]["details"][0]["params"] == {"max": 59}
    assert (await create(client, planner, end_time="09:00", break_minutes=59)).is_success

    shift_id = await workforce.shift("08:00", "16:00", break_minutes=60)
    refused = await change(client, planner, shift_id, end_time="09:00")
    assert field_errors(refused) == {("break_minutes", "out_of_range")}


@pytest.mark.parametrize(
    "values",
    [
        {"start_time": "24:00"},
        {"end_time": "8:00"},
        {"end_time": "08:00:30"},
        {"break_minutes": -1},
        {"break_minutes": 721},
    ],
)
async def test_refuses_what_no_clock_shows(
    client: httpx.AsyncClient, planner: Caller, values: dict[str, Any]
) -> None:
    refused = await create(client, planner, **values)
    assert error_code(refused) == (422, "validation_error")
    assert {field for field, _ in field_errors(refused)} == set(values)


async def test_needs_a_name_and_a_code_of_its_own(
    client: httpx.AsyncClient, planner: Caller
) -> None:
    unnamed = await create(client, planner, name_en=None)
    assert field_errors(unnamed) == {("name_en", "required"), ("name_ar", "required")}
    assert (await create(client, planner)).status_code == 201
    taken = await create(client, planner, code="DAY")
    assert (taken.status_code, field_errors(taken)) == (409, {("code", "not_unique")})


async def test_new_hours_are_every_schedules(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """So they are refused where the shift of a neighbouring day would no longer fit."""
    night = await workforce.shift("20:00", "06:00")
    early = await workforce.shift("06:00", "14:00")
    schedule_id = await workforce.schedule({1: night, 2: early})

    refused = await change(client, planner, night, end_time="06:01")
    assert error_code(refused) == (409, "attendance.shifts_overlap")
    refused = await change(client, planner, early, start_time="05:59")
    assert error_code(refused) == (409, "attendance.shifts_overlap")
    changed = await change(client, planner, night, start_time="19:00")
    assert (changed.status_code, changed.json()["version"]) == (200, 2)
    schedule = await client.get(f"{SCHEDULES}/{schedule_id}", headers=planner.headers)
    assert schedule.json()["days"][0]["shift"]["start_time"] == "19:00"


async def test_a_version_is_changed_once(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    shift_id = await workforce.shift()
    assert (await change(client, planner, shift_id, name_en="Renamed")).json()["version"] == 2
    stale = await change(client, planner, shift_id, name_en="Again")
    assert error_code(stale) == (409, "version_conflict")


async def test_a_shift_in_a_schedule_is_only_deactivated(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """It stays in the schedules that have it, and no other can choose it."""
    shift_id = await workforce.shift()
    await workforce.schedule({1: shift_id})
    url = f"{SHIFTS}/{shift_id}"
    in_use = await client.delete(url, headers=planner.headers)
    assert error_code(in_use) == (409, "record_in_use")
    off = await client.post(
        f"{url}/actions/deactivate", headers=planner.headers, json={"version": 1}
    )
    assert off.json()["status"] == "inactive"
    body = {"code": "NEW", "name_en": "New", "days": [{"day": 1, "shift_id": str(shift_id)}]}
    refused = await client.post(SCHEDULES, headers=planner.headers, json=body)
    assert field_errors(refused) == {("days.0.shift_id", "inactive_reference")}


async def test_filters_and_searches(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    night = await workforce.shift(code="NIGHT", name_ar="وردية ليلية")
    old = await workforce.shift(code="OLD", status="inactive")

    async def ids(**params: str) -> list[str]:
        response = await client.get(SHIFTS, headers=planner.headers, params=params)
        return [item["id"] for item in response.json()["items"]]

    assert await ids() == [str(night), str(old)]
    assert await ids(sort="-code") == [str(old), str(night)]
    assert await ids(status="active") == [str(night)]
    assert await ids(q="ليلية") == [str(night)]
