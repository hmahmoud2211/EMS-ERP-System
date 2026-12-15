"""The days of a work calendar over HTTP: `/calendar-days` (D-093)."""

import uuid
from datetime import date
from typing import Any

import httpx
import pytest

from app.modules.calendar.permissions import VIEW
from app.modules.calendar.tests.support import DAYS, Agenda
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


@pytest.fixture
async def member(agenda: Agenda) -> Caller:
    return agenda.caller(await agenda.person(), VIEW)


async def asked(
    client: httpx.AsyncClient, caller: Caller, start: str, end: str, **params: str
) -> httpx.Response:
    params |= {"start_date": start, "end_date": end}
    return await client.get(DAYS, headers=caller.headers, params=params)


async def days(client: httpx.AsyncClient, caller: Caller, **params: str) -> dict[str, Any]:
    """Wednesday to Friday."""
    response = await asked(client, caller, "2027-03-10", "2027-03-12", **params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_says_what_each_day_is(
    client: httpx.AsyncClient, member: Caller, agenda: Agenda
) -> None:
    calendar_id = await agenda.work_calendar(is_default=True, name_en="Synthetic week")
    await agenda.holiday(calendar_id, date(2027, 3, 11), is_half_day=True, name_ar="عطلة")
    answer = await days(client, member)
    assert answer["calendar"] == {
        "id": str(calendar_id),
        "name_en": "Synthetic week",
        "name_ar": None,
    }
    assert (answer["timezone"], answer["working_days"]) == ("Africa/Cairo", "1.5")
    hours = {"start_time": "09:00", "end_time": "17:00"}
    holiday = {"name_en": "Synthetic holiday", "name_ar": "عطلة"}
    assert answer["days"] == [
        {"date": "2027-03-10", "kind": "working", "holiday": None} | hours,
        {"date": "2027-03-11", "kind": "half_holiday", "holiday": holiday} | hours,
        {"date": "2027-03-12", "kind": "day_off", "holiday": None}
        | {"start_time": None, "end_time": None},
    ]


async def test_uses_the_callers_branch_or_the_calendar_named(
    client: httpx.AsyncClient, member: Caller, agenda: Agenda
) -> None:
    default = await agenda.work_calendar(is_default=True)
    own = await agenda.work_calendar((1, 5), branches=[agenda.records.branch_id])
    other = await agenda.work_calendar((3,))
    assert (await days(client, member))["calendar"]["id"] == str(own)
    named = await days(client, member, work_calendar_id=str(other))
    assert (named["calendar"]["id"], named["working_days"]) == (str(other), "1")
    # An account without an employee record here has no branch.
    stranger = Caller(uuid.uuid7(), agenda.organization_id)
    agenda.grants.grant(stranger.user_id, agenda.organization_id, VIEW)
    assert (await days(client, stranger))["calendar"]["id"] == str(default)


async def test_without_a_calendar_there_are_no_days(
    client: httpx.AsyncClient, member: Caller
) -> None:
    """The app then shows plain dates, and shades none of them."""
    assert await days(client, member) == {
        "calendar": None,
        "timezone": "Africa/Cairo",
        "working_days": None,
        "days": [],
    }


async def test_another_organizations_calendar_is_missing(
    client: httpx.AsyncClient, member: Caller, elsewhere: Agenda
) -> None:
    theirs = str(await elsewhere.work_calendar())
    response = await asked(client, member, "2027-03-10", "2027-03-12", work_calendar_id=theirs)
    assert error_code(response) == (404, "not_found")


async def test_a_year_at_most(client: httpx.AsyncClient, member: Caller, agenda: Agenda) -> None:
    await agenda.work_calendar(is_default=True)
    leap_year = await asked(client, member, "2028-01-01", "2028-12-31")
    assert len(leap_year.json()["days"]) == 366
    for end in ("2029-01-01", "2027-12-31"):
        response = await asked(client, member, "2028-01-01", end)
        assert error_code(response) == (422, "validation_error")
        assert field_errors(response) == {("end_date", "out_of_range")}
    missing = await client.get(DAYS, headers=member.headers)
    assert field_errors(missing) == {("start_date", "required"), ("end_date", "required")}
