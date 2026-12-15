"""The holidays of a work calendar over HTTP (D-093)."""

import uuid
from datetime import date
from typing import Any

import httpx
import pytest

from app.modules.calendar.permissions import HOLIDAYS_MANAGE, VIEW
from app.modules.calendar.tests.support import CALENDARS, Agenda
from app.shared.services.locks import lock_key
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.locks import held_advisory_locks

DAY = "2027-03-10"


@pytest.fixture
async def admin(agenda: Agenda) -> Caller:
    return agenda.caller(await agenda.person(), VIEW, HOLIDAYS_MANAGE)


@pytest.fixture
async def calendar_id(agenda: Agenda) -> uuid.UUID:
    return await agenda.work_calendar()


async def entered(
    client: httpx.AsyncClient, admin: Caller, calendar_id: uuid.UUID, **values: Any
) -> httpx.Response:
    payload = {"name_en": "Synthetic holiday", "starts_on": DAY} | values
    return await client.post(
        f"{CALENDARS}/{calendar_id}/holidays", headers=admin.headers, json=payload
    )


@pytest.mark.parametrize(
    ("values", "ends_on"),
    [
        ({}, DAY),
        ({"is_half_day": True}, DAY),
        ({"ends_on": DAY}, DAY),
        # A month at most: 31 days.
        ({"ends_on": "2027-04-09"}, "2027-04-09"),
    ],
)
async def test_enters_a_holiday(
    client: httpx.AsyncClient,
    admin: Caller,
    agenda: Agenda,
    calendar_id: uuid.UUID,
    values: dict[str, Any],
    ends_on: str,
) -> None:
    response = await entered(client, admin, calendar_id, name_ar="عطلة تجريبية", **values)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["starts_on"], body["ends_on"]) == (DAY, ends_on)
    assert body["is_half_day"] is values.get("is_half_day", False)
    assert body["name_ar"] == "عطلة تجريبية"
    # None is added to a calendar that is being deleted.
    key = lock_key("calendar.work_calendars", agenda.organization_id)
    assert key in await held_advisory_locks(agenda.session)


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"name_en": None}, ("name_en", "required")),
        ({"ends_on": "2027-03-09"}, ("ends_on", "out_of_range")),
        ({"ends_on": "2027-04-10"}, ("ends_on", "out_of_range")),
        ({"ends_on": "2027-03-11", "is_half_day": True}, ("ends_on", "out_of_range")),
        ({"starts_on": "10/03/2027"}, ("starts_on", "invalid_format")),
    ],
)
async def test_refuses_a_holiday_that_makes_no_sense(
    client: httpx.AsyncClient,
    admin: Caller,
    calendar_id: uuid.UUID,
    values: dict[str, Any],
    problem: tuple[str, str],
) -> None:
    response = await entered(client, admin, calendar_id, **values)
    assert error_code(response) == (422, "validation_error")
    assert problem in field_errors(response)


async def test_a_change_is_checked_with_what_stays(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, calendar_id: uuid.UUID
) -> None:
    holiday_id = await agenda.holiday(calendar_id, date(2027, 3, 10), date(2027, 3, 12))
    url = f"{CALENDARS}/{calendar_id}/holidays/{holiday_id}"

    async def change(version: int, **values: Any) -> httpx.Response:
        return await client.patch(url, headers=admin.headers, json={"version": version} | values)

    for values in ({"is_half_day": True}, {"starts_on": "2027-03-13"}):
        refused = await change(1, **values)
        assert field_errors(refused) == {("ends_on", "out_of_range")}, values
    assert error_code(await change(1, name_en=None)) == (422, "validation_error")
    assert error_code(await change(2, ends_on="2027-03-10")) == (409, "version_conflict")
    changed = await change(1, ends_on="2027-03-10", is_half_day=True)
    assert changed.status_code == 200, changed.text
    assert (changed.json()["is_half_day"], changed.json()["version"]) == (True, 2)


async def test_one_holiday_starts_on_a_day_of_a_calendar(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, calendar_id: uuid.UUID
) -> None:
    first = await agenda.holiday(calendar_id, date(2027, 3, 10))
    other = await agenda.holiday(calendar_id, date(2027, 3, 11))
    twice = await entered(client, admin, calendar_id)
    moved = await client.patch(
        f"{CALENDARS}/{calendar_id}/holidays/{other}",
        headers=admin.headers,
        json={"version": 1, "starts_on": DAY},
    )
    for response in (twice, moved):
        assert error_code(response) == (409, "duplicate_record")
        assert field_errors(response) == {("starts_on", "not_unique")}
    # Another calendar has its own, and a deleted one makes room.
    assert (await entered(client, admin, await agenda.work_calendar())).status_code == 201
    url = f"{CALENDARS}/{calendar_id}/holidays/{first}"
    assert (await client.delete(url, headers=admin.headers)).status_code == 204
    assert (await entered(client, admin, calendar_id)).status_code == 201


async def test_lists_one_calendars_holidays_by_date(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, calendar_id: uuid.UUID
) -> None:
    for day in (date(2028, 1, 5), date(2027, 3, 10), date(2027, 8, 2)):
        await agenda.holiday(calendar_id, day)
    await agenda.holiday(await agenda.work_calendar(), date(2027, 5, 1))

    async def starts(**params: str) -> list[str]:
        url = f"{CALENDARS}/{calendar_id}/holidays"
        page = await client.get(url, headers=admin.headers, params=params)
        assert page.status_code == 200, page.text
        return [item["starts_on"] for item in page.json()["items"]]

    assert await starts() == ["2027-03-10", "2027-08-02", "2028-01-05"]
    assert await starts(ends_on__gte="2027-08-01", starts_on__lt="2028-01-01") == ["2027-08-02"]


async def test_a_holiday_is_reached_through_its_own_calendar(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, calendar_id: uuid.UUID
) -> None:
    holiday_id = await agenda.holiday(calendar_id, date(2027, 3, 10))
    wrong = f"{CALENDARS}/{await agenda.work_calendar()}/holidays/{holiday_id}"
    for response in (
        await client.patch(wrong, headers=admin.headers, json={"version": 1, "name_en": "X"}),
        await client.delete(wrong, headers=admin.headers),
    ):
        assert error_code(response) == (404, "not_found")
