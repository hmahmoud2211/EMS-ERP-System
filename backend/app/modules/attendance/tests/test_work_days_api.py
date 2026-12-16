"""What somebody is to work, day by day: `/work-days` and `/me/work-days` (D-103).

The rota has two days on, two nights on, and four days off, from `SUNDAY`. The work calendar has
Sunday to Thursday, 09:00 to 17:00. The organization is in Cairo.
"""

import uuid
from datetime import date
from typing import Any

import httpx

from app.modules.approvals.tests.support import Person
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.tests.support import (
    OWN_WORK_DAYS,
    ROTA,
    SUNDAY,
    WORK_DAYS,
    Workforce,
    day,
    planned,
)
from app.modules.employees.tests.api import set_status
from app.modules.organizations.interface import Organization
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def kinds(days: list[dict[str, Any]]) -> list[str | None]:
    return [each["kind"] for each in days]


def hours(each: dict[str, Any]) -> tuple[str, str]:
    """When it begins and ends, in UTC."""
    return each["work"]["starts_at"], each["work"]["ends_at"]


async def test_without_a_schedule_the_work_calendar_says(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person = await workforce.person()
    calendar_id = await workforce.work_calendar(is_default=True)
    await workforce.holiday(calendar_id, day(1))
    await workforce.holiday(calendar_id, day(2), is_half_day=True, name_ar="عطلة")
    days = await planned(client, planner, person, day(0), day(6))
    assert kinds(days) == ["working", "holiday", "half_holiday", "working", "working"] + (
        ["day_off"] * 2
    )
    assert {each["source"] for each in days} == {"calendar"}
    assert days[0] == {
        "date": "2027-03-07",
        "kind": "working",
        "source": "calendar",
        "work": {
            "start_time": "09:00",
            "end_time": "17:00",
            "timezone": "Africa/Cairo",
            "starts_at": "2027-03-07T07:00:00Z",
            "ends_at": "2027-03-07T15:00:00Z",
            "break_minutes": 0,
            "work_mode": "office",
            "business_location": None,
            "shift": None,
        },
        "holiday": None,
        "time_off": None,
    }
    assert (days[1]["work"], days[1]["holiday"]["name_en"]) == (None, "Synthetic holiday")
    # How much of half a holiday is worked is for P3-05: the hours are the whole day's.
    assert hours(days[2]) == ("2027-03-09T07:00:00Z", "2027-03-09T15:00:00Z")
    assert days[2]["holiday"] == {
        "name_en": "Synthetic holiday",
        "name_ar": "عطلة",
        "is_half_day": True,
    }
    assert days[5]["work"] is None


async def test_the_calendar_is_their_branchs(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, branch_id = await workforce.person(), await workforce.branch()
    employee = await workforce.staff.factories.employees.placed_in(
        workforce.session, workforce.records, branch_id=branch_id
    )
    of_that_branch = Person(uuid.uuid7(), employee.id)
    await workforce.work_calendar(is_default=True)
    await workforce.work_calendar((6,), branches=[branch_id], timezone="Asia/Riyadh")
    assert kinds(await planned(client, planner, person, day(0), day(1))) == ["working"] * 2
    [saturday] = await planned(client, planner, of_that_branch, day(6))
    assert hours(saturday) == ("2027-03-13T06:00:00Z", "2027-03-13T14:00:00Z")
    assert kinds(await planned(client, planner, of_that_branch, day(0))) == ["day_off"]


async def test_nothing_is_guessed(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Without a work calendar and a schedule, nothing says whether a day is worked."""
    person, week = await workforce.person(), await workforce.week()
    unknown = {"kind": None, "source": None, "work": None, "holiday": None, "time_off": None}
    assert await planned(client, planner, person) == [{"date": SUNDAY.isoformat()} | unknown]
    await workforce.assigned(person, week, day(1), day(1))
    days = await planned(client, planner, person, day(0), day(2))
    assert kinds(days) == [None, "working", None]
    # The schedule's hours are then in the organization's time zone.
    assert days[1]["work"]["timezone"] == "Africa/Cairo"


async def test_a_schedule_comes_before_the_calendar(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, plant = await workforce.person(), await workforce.location(code="PLANT")
    await workforce.work_calendar(is_default=True)
    shift_id = await workforce.shift("07:00", "15:30", code="EARLY", break_minutes=30)
    modes = {5: WorkMode.REMOTE, 6: WorkMode.SITE}
    week = await workforce.schedule(dict.fromkeys((4, 5, 6), shift_id), modes)
    await workforce.assigned(person, week, day(4), business_location_id=plant)
    sunday, *_, thursday, friday, saturday = await planned(client, planner, person, day(0), day(6))
    assert (sunday["source"], thursday["source"]) == ("calendar", "schedule")
    work = thursday["work"]
    assert (work["shift"]["code"], work["break_minutes"]) == ("EARLY", 30)
    assert (work["start_time"], work["end_time"]) == ("07:00", "15:30")
    assert hours(thursday) == ("2027-03-11T05:00:00Z", "2027-03-11T13:30:00Z")
    assert (work["work_mode"], work["business_location"]["code"]) == ("office", "PLANT")
    # At home, nobody is at the location their schedule names.
    assert (friday["work"]["work_mode"], friday["work"]["business_location"]) == ("remote", None)
    assert saturday["work"]["business_location"]["code"] == "PLANT"
    [next_sunday] = await planned(client, planner, person, day(7))
    assert (next_sunday["kind"], next_sunday["source"]) == ("day_off", "schedule")


async def test_a_night_belongs_to_the_day_it_begins_on(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, rota = await workforce.person(), await workforce.rota()
    await workforce.assigned(person, rota, day(0))
    days = await planned(client, planner, person, day(0), day(ROTA))
    assert kinds(days) == ["working"] * 4 + ["day_off"] * 4 + ["working"]
    assert hours(days[1]) == ("2027-03-08T06:00:00Z", "2027-03-08T18:00:00Z")
    assert hours(days[2]) == ("2027-03-09T18:00:00Z", "2027-03-10T06:00:00Z")
    assert (days[2]["work"]["start_time"], days[2]["work"]["end_time"]) == ("20:00", "08:00")


async def test_crews_of_one_rota_follow_each_other(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Four crews, two days apart: at any time one has the day, and another one the night."""
    crews, rota = await workforce.people(4), await workforce.rota()
    for number, person in enumerate(crews):
        await workforce.assigned(person, rota, day(0), cycle_offset=number * 2)
    starts = []
    for person in crews:
        days = await planned(client, planner, person, day(0), day(ROTA - 1))
        starts.append([each["work"]["start_time"] if each["work"] else "" for each in days])
    for on_the_day in zip(*starts, strict=True):
        assert sorted(on_the_day) == ["", "", "08:00", "20:00"]
    # An offset is how far ahead they are: the second crew begins with the nights.
    assert starts[1] == starts[0][2:] + starts[0][:2]


async def test_the_cycle_goes_back_before_its_first_day_too(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Its day 1 only says where the cycle is, not when it begins to apply."""
    person, rota = await workforce.person(), await workforce.rota()
    await workforce.assigned(person, rota, day(-30))
    days = await planned(client, planner, person, day(-ROTA), day(-1))
    assert kinds(days) == ["working"] * 4 + ["day_off"] * 4


async def test_holidays_are_off_where_the_schedule_follows_them(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """The holiday is shown also to whoever works through it, and to whoever is off anyway."""
    office, plant = await workforce.people(2)
    calendar_id = await workforce.work_calendar(is_default=True)
    await workforce.holiday(calendar_id, day(0))
    await workforce.holiday(calendar_id, day(1), is_half_day=True)
    await workforce.holiday(calendar_id, day(5))
    await workforce.assigned(office, await workforce.week(), day(0))
    await workforce.assigned(plant, await workforce.rota(), day(0))
    whole, half, *_, friday = await planned(client, planner, office, day(0), day(5))
    assert (whole["kind"], whole["source"], whole["work"]) == ("holiday", "schedule", None)
    assert (half["kind"], half["work"]["start_time"]) == ("half_holiday", "08:00")
    assert (friday["kind"], friday["holiday"]["name_en"]) == ("day_off", "Synthetic holiday")
    days = await planned(client, planner, plant, day(0), day(1))
    assert kinds(days) == ["working", "working"]
    assert all(each["holiday"] for each in days)


async def test_a_shift_given_for_a_day_comes_first(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Before the schedule, before the holidays, and on a day off."""
    person, plant = await workforce.person(), await workforce.location(code="PLANT")
    calendar_id = await workforce.work_calendar(is_default=True)
    await workforce.holiday(calendar_id, day(0))
    night = await workforce.shift("20:00", "08:00", code="NIGHT")
    await workforce.assigned(person, await workforce.week(), day(0), business_location_id=plant)
    await workforce.given(person, night, day(0))
    await workforce.given(person, None, day(1))
    await workforce.given(person, night, day(5), work_mode="remote")
    holiday, monday, *_, friday = await planned(client, planner, person, day(0), day(5))
    assert (holiday["kind"], holiday["source"]) == ("working", "shift")
    assert holiday["holiday"]["name_en"] == "Synthetic holiday"
    assert holiday["work"]["shift"]["code"] == "NIGHT"
    # Where their schedule says, as nobody named another place.
    assert holiday["work"]["business_location"]["code"] == "PLANT"
    assert (monday["kind"], monday["source"], monday["work"]) == ("day_off", "shift", None)
    assert (friday["kind"], friday["work"]["work_mode"]) == ("working", "remote")
    assert friday["work"]["business_location"] is None


async def test_a_shift_may_be_at_another_location(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person, shift_id = await workforce.person(), await workforce.shift()
    usual, other = await workforce.location(), await workforce.location(code="OTHER")
    await workforce.assigned(person, await workforce.week(), day(0), business_location_id=usual)
    await workforce.given(person, shift_id, day(0), work_mode="site", business_location_id=other)
    [only] = await planned(client, planner, person)
    assert only["work"]["business_location"]["code"] == "OTHER"


async def test_the_hours_are_in_the_schedules_time_zone(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Of a shift given for one of its days too. Without one, in the work calendar's."""
    abroad, at_home = await workforce.people(2)
    await workforce.work_calendar(is_default=True, timezone="Europe/Athens")
    week = await workforce.week(timezone="Asia/Riyadh")
    await workforce.assigned(abroad, week, day(0))
    await workforce.assigned(at_home, await workforce.week(), day(0))
    await workforce.given(abroad, await workforce.shift("10:00", "14:00"), day(1))
    first, second = await planned(client, planner, abroad, day(0), day(1))
    assert (first["work"]["timezone"], hours(first)[0]) == ("Asia/Riyadh", "2027-03-07T05:00:00Z")
    assert hours(second) == ("2027-03-08T07:00:00Z", "2027-03-08T11:00:00Z")
    assert (second["work"]["start_time"], second["work"]["timezone"]) == ("10:00", "Asia/Riyadh")
    [home] = await planned(client, planner, at_home)
    assert home["work"]["timezone"] == "Europe/Athens"


async def test_the_clock_changes_during_a_night(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """Cairo moves its clocks forward an hour on 2027-04-30, and back on 2027-10-29. The shift
    still ends at 08:00, so one night has 11 hours and the other 13."""
    person, night = await workforce.person(), await workforce.shift("20:00", "08:00")
    spring, autumn = date(2027, 4, 29), date(2027, 10, 28)
    for on in (spring, autumn):
        await workforce.given(person, night, on)
    [short] = await planned(client, planner, person, spring)
    assert hours(short) == ("2027-04-29T18:00:00Z", "2027-04-30T05:00:00Z")
    [long] = await planned(client, planner, person, autumn)
    assert hours(long) == ("2027-10-28T17:00:00Z", "2027-10-29T06:00:00Z")
    assert long["work"]["end_time"] == "08:00"


async def test_only_the_days_they_are_employed(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    """They joined on 2026-01-04, and their last day is the Tuesday."""
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), date(2025, 1, 1))
    joined = await planned(client, planner, person, date(2026, 1, 1), date(2026, 1, 5))
    assert [each["date"] for each in joined] == ["2026-01-04", "2026-01-05"]
    await set_status(workforce.session, person.employee_id, "left", left_on=day(2))
    days = await planned(client, planner, person, day(0), day(6))
    assert [each["date"] for each in days] == [day(n).isoformat() for n in range(3)]
    assert await planned(client, planner, person, day(3), day(6)) == []


async def test_a_quarter_at_most(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    person = await workforce.person()
    assert len(await planned(client, planner, person, day(0), day(91))) == 92

    async def refusal(first: date, last: date) -> httpx.Response:
        params = {
            "employee_id": str(person.employee_id),
            "start_date": first.isoformat(),
            "end_date": last.isoformat(),
        }
        return await client.get(WORK_DAYS, headers=planner.headers, params=params)

    for last in (92, -1):
        refused = await refusal(day(0), day(last))
        assert error_code(refused) == (422, "validation_error")
        assert field_errors(refused) == {("end_date", "out_of_range")}
    # A day no calendar of theirs could have, where counting days would go past the first one.
    refused = await refusal(date(1, 1, 1), date(1, 1, 2))
    assert error_code(refused) == (400, "invalid_query_parameter")
    assert ("start_date", "out_of_range") in field_errors(refused)


async def test_ones_own_days_need_no_permission(
    client: httpx.AsyncClient, workforce: Workforce
) -> None:
    person, colleague = await workforce.people(2)
    await workforce.assigned(person, await workforce.rota(), day(0))
    await workforce.assigned(colleague, await workforce.week(), day(0))
    params = {"start_date": day(0).isoformat(), "end_date": day(2).isoformat()}
    me = Caller(person.user_id, workforce.organization_id)
    response = await client.get(OWN_WORK_DAYS, headers=me.headers, params=params)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["employee"]["id"] == str(person.employee_id)
    starts = [each["work"]["start_time"] for each in body["days"]]
    assert starts == ["08:00", "08:00", "20:00"]
    others = {"employee_id": str(person.employee_id)} | params
    denied = await client.get(WORK_DAYS, headers=me.headers, params=others)
    assert error_code(denied) == (403, "permission_denied")


async def test_a_member_who_is_no_employee_has_no_days(
    client: httpx.AsyncClient, workforce: Workforce
) -> None:
    params = {"start_date": day(0).isoformat(), "end_date": day(0).isoformat()}
    member = Caller(workforce.records.user_id, workforce.organization_id)
    response = await client.get(OWN_WORK_DAYS, headers=member.headers, params=params)
    assert error_code(response) == (404, "not_found")


async def test_the_organizations_time_zone_when_nothing_else_names_one(
    client: httpx.AsyncClient, planner: Caller, workforce: Workforce
) -> None:
    organization = await workforce.session.get_one(Organization, workforce.organization_id)
    organization.timezone = "Asia/Dubai"
    await workforce.session.commit()
    person = await workforce.person()
    await workforce.given(person, await workforce.shift("08:00", "12:00"), day(0))
    [only] = await planned(client, planner, person)
    assert hours(only) == ("2027-03-07T04:00:00Z", "2027-03-07T08:00:00Z")
