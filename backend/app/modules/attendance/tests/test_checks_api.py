"""Checking in and out: `/me/attendance` (D-104). The clock is the test's; the shift is 08:00 to
16:00 in Cairo."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import NOW, Timeclock
from app.modules.employees.tests.api import set_status
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

KEY = "Idempotency-Key"


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    """Works every day but Friday and Saturday."""
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(-30))
    return person


async def test_a_day_at_work(timeclock: Timeclock, person: Person) -> None:
    before = await timeclock.state(person, "0 07:50")
    assert before["day"]["date"] == str(day(0))
    assert (before["day"]["attendance"], before["open_stay"]) == (None, None)
    assert (before["can_check_in"], before["location_check"]) == (True, "off")

    inside = await timeclock.checked(person, "0 08:05")
    stay = inside["open_stay"]
    assert inside["can_check_in"] is False
    assert inside["day"]["attendance"] == {
        "status": "open",
        "is_closed": False,
        "worked_minutes": 0,
        "late_minutes": 5,
        "early_leave_minutes": 0,
        "extra_minutes": 0,
        "overtime_minutes": 0,
        "stays": [stay],
    }
    assert stay == {
        "id": stay["id"],
        "check_in_at": "2027-03-07T06:05:00Z",
        "check_out_at": None,
        "check_in_received_at": "2027-03-07T06:05:00Z",
        "check_out_received_at": None,
        "check_in_method": "mobile",
        "check_out_method": None,
        "work_mode": "office",
        "business_location": None,
        "check_in_place": None,
        "check_out_place": None,
        "check_in_distance_meters": None,
        "check_out_distance_meters": None,
    }

    response = await timeclock.check(person, "out", "0 16:30")
    after = response.json()
    assert (after["open_stay"], after["can_check_in"]) == (None, True)
    [kept] = after["day"]["attendance"]["stays"]
    assert kept == stay | {
        "check_out_at": "2027-03-07T14:30:00Z",
        "check_out_received_at": "2027-03-07T14:30:00Z",
        "check_out_method": "mobile",
    }
    assert await timeclock.came_to(person) == ("present", 505, 5, 0, 25)


async def test_as_often_as_they_come_and_go(timeclock: Timeclock, person: Person) -> None:
    await timeclock.checked(person, "0 08:00", "0 12:00", "0 13:00", "0 16:00")
    assert await timeclock.came_to(person) == ("present", 420, 0, 0, 0)
    assert len(await timeclock.stays(person)) == 2
    record = await timeclock.record(person)
    assert (record.closed_at, record.closes_at) == (None, at("1 05:00"))


async def test_the_same_request_twice_counts_once(timeclock: Timeclock, person: Person) -> None:
    headers = timeclock.caller(person).headers | {KEY: str(uuid.uuid7())}
    first = await timeclock.client.post(f"{NOW}/actions/check-in", headers=headers, json={})
    timeclock.now = at("0 08:01")
    again = await timeclock.client.post(f"{NOW}/actions/check-in", headers=headers, json={})
    assert (again.status_code, again.json()) == (200, first.json())
    assert again.headers["Idempotent-Replayed"] == "true"
    assert len(await timeclock.stays(person)) == 1


@pytest.mark.parametrize("action", ["in", "out"])
async def test_a_key_is_required(timeclock: Timeclock, person: Person, action: str) -> None:
    refused = await timeclock.client.post(
        f"{NOW}/actions/check-{action}", headers=timeclock.caller(person).headers, json={}
    )
    assert error_code(refused) == (400, "malformed_request")
    assert field_errors(refused) == {(KEY, "required")}


async def test_one_is_in_or_out(timeclock: Timeclock, person: Person) -> None:
    nobody = await timeclock.check(person, "out", "0 08:00")
    assert error_code(nobody) == (409, "attendance.not_checked_in")
    await timeclock.checked(person, "0 08:00")
    twice = await timeclock.check(person, "in", "0 09:00")
    assert error_code(twice) == (409, "attendance.already_checked_in")
    left = await timeclock.check(person, "out", "0 10:00")
    assert left.status_code == 200
    again = await timeclock.check(person, "out", "0 11:00")
    assert error_code(again) == (409, "attendance.not_checked_in")


async def test_what_the_phone_kept_while_offline(timeclock: Timeclock, person: Person) -> None:
    timeclock.now = at("0 18:00")
    await timeclock.check(person, "in", occurred_at=at("0 08:00").isoformat())
    out = await timeclock.check(person, "out", occurred_at="2027-03-07T16:00:00+02:00")
    [stay] = out.json()["day"]["attendance"]["stays"]
    assert (stay["check_in_at"], stay["check_in_received_at"]) == (
        "2027-03-07T06:00:00Z",
        "2027-03-07T16:00:00Z",
    )
    assert (stay["check_out_at"], stay["check_out_received_at"]) == (
        "2027-03-07T14:00:00Z",
        "2027-03-07T16:00:00Z",
    )
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)


async def test_how_long_it_may_wait(timeclock: Timeclock, person: Person) -> None:
    moment = at("0 08:00").isoformat()
    timeclock.now = at("3 08:01")
    late = await timeclock.check(person, "in", occurred_at=moment)
    assert error_code(late) == (409, "attendance.too_old")
    timeclock.now = at("3 08:00")
    assert (await timeclock.check(person, "in", occurred_at=moment)).status_code == 200


async def test_the_organization_says_how_long_it_may_wait(
    timeclock: Timeclock, person: Person
) -> None:
    await timeclock.settings(offline_hours=2)
    timeclock.now = at("0 10:01")
    late = await timeclock.check(person, "in", occurred_at=at("0 08:00").isoformat())
    assert error_code(late) == (409, "attendance.too_old")


async def test_a_phone_that_is_fast(timeclock: Timeclock, person: Person) -> None:
    timeclock.now = at("0 08:00")
    ahead = await timeclock.check(person, "in", occurred_at=at("0 08:03").isoformat())
    assert error_code(ahead) == (422, "validation_error")
    assert field_errors(ahead) == {("occurred_at", "out_of_range")}
    slightly = await timeclock.check(person, "in", occurred_at=at("0 08:02").isoformat())
    assert slightly.json()["open_stay"]["check_in_at"] == "2027-03-07T06:00:00Z"


async def test_a_time_needs_its_zone(timeclock: Timeclock, person: Person) -> None:
    refused = await timeclock.check(person, "in", occurred_at="2027-03-07T08:00:00")
    assert error_code(refused) == (422, "validation_error")


async def test_times_follow_one_another(timeclock: Timeclock, person: Person) -> None:
    await timeclock.checked(person, "0 08:00")
    timeclock.now = at("0 12:00")
    for action, moment in (("out", "0 07:00"), ("out", "0 08:00"), ("in", "0 07:59")):
        refused = await timeclock.check(person, action, occurred_at=at(moment).isoformat())
        assert error_code(refused) == (409, "attendance.out_of_order"), (action, moment)
    await timeclock.check(person, "out")
    before = await timeclock.check(person, "in", occurred_at=at("0 11:59").isoformat())
    assert error_code(before) == (409, "attendance.out_of_order")
    assert (await timeclock.check(person, "in")).status_code == 200


async def test_a_night_is_the_day_it_began_on(timeclock: Timeclock, workforce: Workforce) -> None:
    person, night = await workforce.person(), await workforce.shift("22:00", "06:00")
    await workforce.assigned(
        person, await workforce.schedule(dict.fromkeys(range(1, 8), night)), day(0)
    )
    await timeclock.checked(person, "0 21:50", "1 01:00", "1 01:30", "1 06:00")
    assert await timeclock.came_to(person) == ("present", 460, 0, 0, 0)
    [_, second] = await timeclock.days(person, 0, 1)
    assert second["attendance"] is None
    assert (await timeclock.state(person, "1 06:05"))["day"]["date"] == str(day(1))


async def test_a_day_nobody_planned(timeclock: Timeclock, person: Person) -> None:
    """On a Friday all of it is extra. With nothing to say what was expected, none of it is."""
    await timeclock.checked(person, "5 10:00", "5 14:00")
    assert await timeclock.came_to(person, 5) == ("present", 240, 0, 0, 240)
    unplanned = await timeclock.workforce.person()
    await timeclock.checked(unplanned, "6 10:00", "6 14:00")
    [found] = await timeclock.days(unplanned, 6)
    assert (found["kind"], found["source"], found["work"]) == (None, None, None)
    assert await timeclock.came_to(unplanned, 6) == ("present", 240, 0, 0, 0)


async def test_a_check_out_that_is_forgotten(timeclock: Timeclock, person: Person) -> None:
    """The next check-in closes the day before. Then only a correction completes it."""
    await timeclock.checked(person, "0 08:00")
    assert (await timeclock.state(person, "1 04:00"))["open_stay"] is not None
    assert (await timeclock.state(person, "1 04:01"))["open_stay"] is None
    too_late = await timeclock.check(person, "out", "1 04:01")
    assert error_code(too_late) == (409, "attendance.check_out_too_late")
    state = await timeclock.checked(person, "1 08:00")
    assert state["day"]["date"] == str(day(1))
    assert await timeclock.came_to(person, 0) == ("incomplete", 0, 0, 0, 0)
    record = await timeclock.record(person, 0)
    assert record.closed_at == at("1 08:00")
    assert await timeclock.came_to(person, 1) == ("open", 0, 0, 0, 0)


async def test_a_check_in_before_the_day_before_is_over(
    timeclock: Timeclock, person: Person
) -> None:
    """They may still check out of it, and come for the next one instead."""
    await timeclock.checked(person, "0 20:00")
    await timeclock.checked(person, "1 08:00", "1 16:00")
    assert await timeclock.came_to(person, 0) == ("incomplete", 0, 0, 0, 0)
    assert await timeclock.came_to(person, 1) == ("present", 480, 0, 0, 0)


async def test_a_check_out_arrives_after_the_day_was_closed(
    timeclock: Timeclock, person: Person
) -> None:
    """It happened in time: the phone was offline."""
    await timeclock.checked(person, "0 08:00")
    record = await timeclock.record(person)
    record.closed_at, record.status = at("1 04:00"), "incomplete"
    await timeclock.workforce.session.commit()
    timeclock.now = at("1 07:00")
    arrived = await timeclock.check(person, "out", occurred_at=at("0 16:00").isoformat())
    assert arrived.status_code == 200
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)
    assert (await timeclock.record(person)).closed_at == at("1 04:00")


async def test_a_check_in_arrives_after_an_absence_was_recorded(
    timeclock: Timeclock, person: Person
) -> None:
    timeclock.now = at("1 06:00")
    await timeclock.check(person, "in", occurred_at=at("0 15:00").isoformat())
    record = await timeclock.record(person)
    record.closed_at, record.status = at("1 04:00"), "absent"
    for stay in await timeclock.stays(person):
        await timeclock.workforce.session.delete(stay)
    await timeclock.workforce.session.commit()

    state = (await timeclock.check(person, "in", occurred_at=at("0 15:00").isoformat())).json()
    # Sixteen hours after it they may still check out, so the day is open again.
    assert state["day"]["attendance"]["status"] == "open"
    assert state["day"]["attendance"]["is_closed"] is False
    await timeclock.check(person, "out")
    assert (await timeclock.came_to(person))[0] == "present"


async def test_where_they_work(timeclock: Timeclock, workforce: Workforce) -> None:
    """As planned, unless they say otherwise."""
    person, shift_id = await workforce.person(), await workforce.shift()
    plant = await workforce.location(code="PLANT", name_en="Synthetic plant")
    week = await workforce.schedule(dict.fromkeys(range(1, 8), shift_id), {7: WorkMode.REMOTE})
    await workforce.assigned(person, week, day(0))
    assert (await timeclock.checked(person, "0 08:00"))["open_stay"]["work_mode"] == "remote"
    said = await timeclock.checked(
        person, "1 08:00", work_mode="site", business_location_id=str(plant)
    )
    assert said["open_stay"]["work_mode"] == "site"
    assert said["open_stay"]["business_location"]["code"] == "PLANT"
    planned = await timeclock.checked(person, "2 08:00")
    assert planned["open_stay"]["work_mode"] == "office"


async def test_a_place_they_say_is_one_of_the_organizations(
    timeclock: Timeclock, person: Person, elsewhere: Workforce
) -> None:
    closed = await timeclock.workforce.location(status="inactive")
    theirs = elsewhere.records.business_location_id
    for location_id, code in ((closed, "inactive_reference"), (theirs, "invalid_reference")):
        refused = await timeclock.check(person, "in", business_location_id=str(location_id))
        assert field_errors(refused) == {("business_location_id", code)}
    remote: dict[str, Any] = {"work_mode": "remote", "business_location_id": str(closed)}
    refused = await timeclock.check(person, "in", **remote)
    assert field_errors(refused) == {("business_location_id", "invalid_choice")}


async def test_only_whoever_is_employed_checks_in(
    timeclock: Timeclock, person: Person, workforce: Workforce
) -> None:
    early = await timeclock.check(person, "in", "-500 08:00")
    assert error_code(early) == (409, "attendance.not_employed")
    nowhere = (
        (await timeclock.state(person))["day"],
        (await timeclock.state(person))["can_check_in"],
    )
    assert nowhere == (None, False)
    await set_status(workforce.session, person.employee_id, "suspended")
    refused = await timeclock.check(person, "in", "0 08:00")
    assert error_code(refused) == (409, "attendance.not_employed")
    assert (await timeclock.state(person))["can_check_in"] is False


async def test_whoever_is_suspended_at_work_may_still_leave(
    timeclock: Timeclock, person: Person, workforce: Workforce
) -> None:
    await timeclock.checked(person, "0 08:00")
    await set_status(workforce.session, person.employee_id, "suspended")
    assert (await timeclock.check(person, "out", "0 10:00")).status_code == 200


async def test_a_member_who_is_no_employee(
    client: httpx.AsyncClient, timeclock: Timeclock, workforce: Workforce
) -> None:
    caller = Caller(workforce.records.user_id, workforce.organization_id)
    response = await client.get(NOW, headers=caller.headers)
    assert error_code(response) == (404, "not_found")


async def test_late_and_early_only_count_beyond_the_grace(
    timeclock: Timeclock, person: Person
) -> None:
    await timeclock.settings(late_grace_minutes=10, early_leave_grace_minutes=5)
    await timeclock.checked(person, "0 08:10", "0 15:55")
    assert await timeclock.came_to(person, 0) == ("present", 465, 0, 0, 0)
    await timeclock.checked(person, "1 08:11", "1 15:54")
    assert await timeclock.came_to(person, 1) == ("present", 463, 11, 6, 0)


async def test_what_they_worked_to_stays_as_it_was(
    timeclock: Timeclock, workforce: Workforce, person: Person
) -> None:
    """Another shift tomorrow changes nothing of what was recorded today."""
    await timeclock.checked(person, "0 08:30", "0 16:00")
    await workforce.given(person, await workforce.shift("08:30", "16:30"), day(0), day(1))
    [today, tomorrow] = await timeclock.days(person, 0, 1)
    assert (today["source"], today["work"]["start_time"]) == ("schedule", "08:00")
    assert today["work"]["shift"]["code"].startswith("SHIFT")
    assert today["attendance"]["late_minutes"] == 30
    assert (tomorrow["source"], tomorrow["work"]["start_time"]) == ("shift", "08:30")
