"""Work schedules over HTTP: the shifts of a week, or of a longer cycle (D-103)."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models import WorkScheduleDay
from app.modules.attendance.tests.support import SCHEDULES, SHIFTS, SUNDAY, Workforce, day
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def days(*shifts: uuid.UUID | None, mode: str = "office") -> list[dict[str, Any]]:
    """From day 1 on. None is off."""
    return [
        {"day": number, "shift_id": str(shift_id), "work_mode": mode}
        for number, shift_id in enumerate(shifts, start=1)
        if shift_id is not None
    ]


async def create(client: httpx.AsyncClient, caller: Caller, **body: Any) -> httpx.Response:
    values = {"code": "plan", "name_en": "Synthetic plan"}
    return await client.post(SCHEDULES, headers=caller.headers, json=values | body)


async def change(
    client: httpx.AsyncClient, caller: Caller, schedule_id: Any, version: int = 1, **changes: Any
) -> httpx.Response:
    return await client.patch(
        f"{SCHEDULES}/{schedule_id}", headers=caller.headers, json={"version": version} | changes
    )


async def test_creates_a_weekly_schedule(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """The days are ISO weekdays, whatever the order they come in. The others are off."""
    shift_id = await workforce.shift("08:00", "16:00", break_minutes=30)
    remote = {"day": 4, "shift_id": str(shift_id), "work_mode": "remote"}
    sent = [remote, {"day": 1, "shift_id": str(shift_id)}]
    created = await create(client, planner, days=sent)
    assert created.status_code == 201, created.text
    schedule = created.json()
    assert created.headers["Location"].endswith(f"{SCHEDULES}/{schedule['id']}")
    assert (schedule["code"], schedule["status"], schedule["version"]) == ("PLAN", "active", 1)
    assert (schedule["cycle_days"], schedule["cycle_starts_on"]) == (7, None)
    assert (schedule["timezone"], schedule["follows_holidays"]) == (None, True)
    assert [(each["day"], each["work_mode"]) for each in schedule["days"]] == [
        (1, "office"),
        (4, "remote"),
    ]
    shift = (await client.get(f"{SHIFTS}/{shift_id}", headers=planner.headers)).json()
    assert schedule["days"][0]["shift"].items() <= shift.items()
    read = await client.get(f"{SCHEDULES}/{schedule['id']}", headers=planner.headers)
    assert read.json() == schedule


async def test_creates_a_rota(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    on, night = await workforce.shift("08:00", "20:00"), await workforce.shift("20:00", "08:00")
    cycle = {"cycle_days": 4, "cycle_starts_on": SUNDAY.isoformat(), "follows_holidays": False}
    created = await create(
        client, planner, **cycle, timezone="Asia/Riyadh", days=days(on, night, mode="site")
    )
    assert created.status_code == 201, created.text
    schedule = created.json()
    assert cycle.items() <= schedule.items()
    assert schedule["timezone"] == "Asia/Riyadh"
    assert {each["work_mode"] for each in schedule["days"]} == {"site"}


async def test_a_cycle_that_is_no_week_names_a_day_1(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    shift_id = await workforce.shift()
    refused = await create(client, planner, cycle_days=14, days=days(shift_id))
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("cycle_starts_on", "required")}

    weekly = await workforce.week()
    refused = await change(client, planner, weekly, cycle_days=14)
    assert field_errors(refused) == {("cycle_starts_on", "required")}
    starts_on = SUNDAY.isoformat()
    longer = await change(client, planner, weekly, cycle_days=14, cycle_starts_on=starts_on)
    assert longer.json()["cycle_days"] == 14
    refused = await change(client, planner, weekly, version=2, cycle_starts_on=None)
    assert field_errors(refused) == {("cycle_starts_on", "required")}
    back = await change(client, planner, weekly, version=2, cycle_days=7, cycle_starts_on=None)
    assert (back.json()["cycle_days"], back.json()["cycle_starts_on"]) == (7, None)


async def test_each_day_is_once_and_within_the_cycle(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    shift_id = str(await workforce.shift())
    sent = [{"day": number, "shift_id": shift_id} for number in (1, 8, 1)]
    refused = await create(client, planner, days=sent)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("days.1.day", "out_of_range"), ("days.2.day", "not_unique")}
    refused = await create(client, planner, days=[])
    assert {field for field, _ in field_errors(refused)} == {"days"}


async def test_a_cycle_is_never_shorter_than_its_days(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    rota = await workforce.rota()
    refused = await change(client, planner, rota, cycle_days=3)
    assert field_errors(refused) == {("cycle_days", "out_of_range")}
    assert refused.json()["error"]["details"][0]["params"] == {"min": 4}
    assert (await change(client, planner, rota, cycle_days=4)).status_code == 200


async def test_shifts_of_neighbouring_days_never_overlap(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    night = await workforce.shift("20:00", "08:00")
    early, late = await workforce.shift("07:59", "15:00"), await workforce.shift("08:00", "15:00")
    refused = await create(client, planner, days=days(late, night, early))
    assert error_code(refused) == (409, "attendance.shifts_overlap")
    assert field_errors(refused) == {("days.2.shift_id", "out_of_range")}
    assert (await create(client, planner, days=days(late, night, late))).status_code == 201

    # The cycle starts again after its last day: here the Sunday's night runs into the Monday.
    week = [*days(early), {"day": 7, "shift_id": str(night)}]
    refused = await create(client, planner, code="week", days=week)
    assert error_code(refused) == (409, "attendance.shifts_overlap")
    assert field_errors(refused) == {("days.0.shift_id", "out_of_range")}


async def test_a_shorter_cycle_brings_its_ends_together(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """No day changed, but the last one now comes right before the first."""
    night, early = await workforce.shift("20:00", "08:00"), await workforce.shift("06:00", "12:00")
    rota = await workforce.schedule({1: early, 3: night}, cycle_days=5, cycle_starts_on=SUNDAY)
    refused = await change(client, planner, rota, cycle_days=3)
    assert error_code(refused) == (409, "attendance.shifts_overlap")
    assert refused.json()["error"]["details"] == []
    assert (await change(client, planner, rota, cycle_days=4)).status_code == 200


async def test_around_the_clock_every_day(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    on_call = await workforce.shift("08:00", "08:00")
    cycle = {"cycle_days": 1, "cycle_starts_on": SUNDAY.isoformat()}
    assert (await create(client, planner, **cycle, days=days(on_call))).status_code == 201


async def test_its_days_are_replaced_together(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce, db_session: AsyncSession
) -> None:
    """The ones that stay keep their row, and the schedule's version goes up once."""
    old, new = await workforce.shift(), await workforce.shift("09:00", "17:00")
    schedule_id = await workforce.schedule({1: old, 2: old, 3: old}, {2: WorkMode.REMOTE})
    sent = [
        {"day": 2, "shift_id": str(new)},
        {"day": 3, "shift_id": str(old)},
        {"day": 4, "shift_id": str(new), "work_mode": "site"},
    ]
    changed = await change(client, planner, schedule_id, days=sent)
    assert changed.status_code == 200, changed.text
    assert changed.json()["version"] == 2
    statement = (
        select(WorkScheduleDay.day, WorkScheduleDay.shift_id, WorkScheduleDay.work_mode)
        .where(WorkScheduleDay.work_schedule_id == schedule_id)
        .order_by(WorkScheduleDay.day)
    )
    rows = [tuple(row) for row in await db_session.execute(statement)]
    assert rows == [(2, new, "office"), (3, old, "office"), (4, new, "site")]
    stale = await change(client, planner, schedule_id, days=sent)
    assert error_code(stale) == (409, "version_conflict")


async def test_an_inactive_shift_may_stay_where_it_is(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce, elsewhere: Workforce
) -> None:
    retired = await workforce.shift(status="inactive")
    other = await workforce.shift(status="inactive")
    schedule_id = await workforce.schedule({1: retired})
    moved = await change(client, planner, schedule_id, days=days(None, retired))
    assert moved.status_code == 200, moved.text
    theirs = await elsewhere.shift()
    refused = await change(client, planner, schedule_id, version=2, days=days(other, theirs))
    assert field_errors(refused) == {
        ("days.0.shift_id", "inactive_reference"),
        ("days.1.shift_id", "invalid_reference"),
    }


async def test_a_schedule_somebody_has_is_only_deactivated(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    schedule_id, person = await workforce.week(), await workforce.person()
    await workforce.assigned(person, schedule_id, day(0))
    in_use = await client.delete(f"{SCHEDULES}/{schedule_id}", headers=planner.headers)
    assert error_code(in_use) == (409, "record_in_use")
    off = await client.post(
        f"{SCHEDULES}/{schedule_id}/actions/deactivate",
        headers=planner.headers,
        json={"version": 1},
    )
    assert (off.json()["status"], len(off.json()["days"])) == ("inactive", 5)

    unused = await workforce.week()
    gone = await client.delete(f"{SCHEDULES}/{unused}", headers=planner.headers)
    assert gone.status_code == 204


@pytest.mark.parametrize(
    "values",
    [
        {"cycle_days": 0},
        {"cycle_days": 113},
        {"timezone": "Mars/Olympus"},
        {"cycle_starts_on": "1899-12-31"},
        {"follows_holidays": None},
    ],
)
async def test_refuses_what_is_out_of_bounds(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce, values: dict[str, Any]
) -> None:
    refused = await create(client, planner, days=days(await workforce.shift()), **values)
    assert error_code(refused) == (422, "validation_error")
    assert {field for field, _ in field_errors(refused)} == set(values)


async def test_lists_schedules_without_their_days(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    first = await workforce.week(code="A-WEEK")
    second = await workforce.rota(code="B-ROTA", status="inactive")

    async def listed(**params: str) -> list[dict[str, Any]]:
        response = await client.get(SCHEDULES, headers=planner.headers, params=params)
        items: list[dict[str, Any]] = response.json()["items"]
        return items

    assert [item["id"] for item in await listed()] == [str(first), str(second)]
    assert "days" not in (await listed())[0]
    assert [item["id"] for item in await listed(status="inactive")] == [str(second)]
    assert [item["id"] for item in await listed(q="week")] == [str(first)]
