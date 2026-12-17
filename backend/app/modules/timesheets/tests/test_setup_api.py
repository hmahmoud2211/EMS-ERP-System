"""What employees can spend their time on, and the day a week begins (D-109). It is a Thursday in
March."""

import uuid
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.timesheets.tests.support import ACTIVITIES, SETTINGS, Office, worked
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def created(office: Office, hr: Caller, **values: Any) -> dict[str, Any]:
    body = {"code": "DESIGN", "name_en": "Synthetic design"} | values
    response = await office.post(ACTIVITIES, hr, body)
    assert response.status_code == 201, response.text
    activity: dict[str, Any] = response.json()
    return activity


# Activity codes


async def test_everybody_reads_the_activities(office: Office, hr: Caller, person: Person) -> None:
    """They fill in their sheets with them, with no permission."""
    design = await created(office, hr)
    site = await created(office, hr, code="SITE", name_en=None, name_ar="موقع")
    assert (design["status"], design["version"]) == ("active", 1)
    off = await office.post(f"{ACTIVITIES}/{site['id']}/actions/deactivate", hr, {"version": 1})
    assert off.json()["status"] == "inactive"
    for params, expected in (
        ({}, ["DESIGN", "SITE"]),
        ({"status": "active"}, ["DESIGN"]),
        ({"q": "موقع"}, ["SITE"]),
        ({"sort": "-code"}, ["SITE", "DESIGN"]),
    ):
        listed = (await office.get(ACTIVITIES, person, **params))["items"]
        assert [each["code"] for each in listed] == expected, params
    assert await office.get(f"{ACTIVITIES}/{design['id']}", person) == design


async def test_an_activity_has_a_code_of_its_own_and_a_name(office: Office, hr: Caller) -> None:
    await created(office, hr)
    taken = await office.post(ACTIVITIES, hr, {"code": "design", "name_en": "Another"})
    assert field_errors(taken) == {("code", "not_unique")}
    nameless = await office.post(ACTIVITIES, hr, {"code": "SITE"})
    assert nameless.status_code == 422


async def test_an_activity_is_renamed(office: Office, hr: Caller) -> None:
    activity = await created(office, hr)
    url = f"{ACTIVITIES}/{activity['id']}"
    body = {"version": 1, "name_ar": "تصميم"}
    renamed = await office.client.patch(url, headers=hr.headers, json=body)
    assert (renamed.json()["name_en"], renamed.json()["name_ar"]) == ("Synthetic design", "تصميم")
    stale = await office.client.patch(url, headers=hr.headers, json=body)
    assert error_code(stale) == (409, "version_conflict")


async def test_an_activity_in_use_is_deactivated_not_deleted(
    office: Office, hr: Caller, person: Person
) -> None:
    used, unused = await created(office, hr), await created(office, hr, code="SITE")
    sheet = await office.saved(person, worked(used["id"]))
    refused = await office.client.delete(f"{ACTIVITIES}/{used['id']}", headers=hr.headers)
    assert error_code(refused) == (409, "record_in_use")
    off = await office.post(f"{ACTIVITIES}/{used['id']}/actions/deactivate", hr, {"version": 1})
    assert off.json()["status"] == "inactive"
    assert (await office.read(person, sheet))["entries"] == sheet["entries"]
    on = await office.post(f"{ACTIVITIES}/{used['id']}/actions/activate", hr, {"version": 2})
    assert on.json()["status"] == "active"
    gone = await office.client.delete(f"{ACTIVITIES}/{unused['id']}", headers=hr.headers)
    assert gone.status_code == 204


# The day a week begins


async def chosen(office: Office, hr: Caller, week_start: int) -> Any:
    return await office.client.put(SETTINGS, headers=hr.headers, json={"week_start": week_start})


def settings(week_start: int, first: int, *, is_locked: bool = False) -> dict[str, Any]:
    """With the week that today is in, from `day(first)` on."""
    week = {"starts_on": str(day(first)), "ends_on": str(day(first + 6))}
    return {"week_start": week_start, "is_locked": is_locked, "current_week": week}


async def test_the_week_that_is_on_is_the_organizations(office: Office, hr: Caller) -> None:
    """Half an hour into Sunday there, which is still Saturday in UTC."""
    office.now = at("7 00:30")
    assert await office.get(SETTINGS, hr) == settings(7, 7)


async def test_a_week_begins_on_the_day_the_organization_chooses(
    office: Office, hr: Caller, person: Person
) -> None:
    """Sunday until then. `day(4)` is today, a Thursday."""
    assert await office.get(SETTINGS, hr) == settings(7, 0)
    for week_start, first in ((6, -1), (1, 1), (5, -2)):
        changed = await chosen(office, hr, week_start)
        assert (changed.status_code, changed.json()) == (200, settings(week_start, first))
    assert (await office.week(person, 4))["starts_on"] == str(day(-2))
    assert (await office.week(person, 5))["starts_on"] == str(day(5))


async def test_the_day_stays_once_there_is_a_sheet(
    office: Office, hr: Caller, person: Person, activity: uuid.UUID
) -> None:
    """Another one would cut through its week."""
    await chosen(office, hr, 6)
    sheet = await office.saved(person, worked(activity))
    assert sheet["week_starts_on"] == str(day(-1))
    refused = await chosen(office, hr, 7)
    assert error_code(refused) == (409, "timesheets.week_in_use")
    assert await office.get(SETTINGS, hr) == settings(6, -1, is_locked=True)
    same = await chosen(office, hr, 6)
    assert (same.status_code, same.json()) == (200, settings(6, -1, is_locked=True))


@pytest.mark.parametrize("week_start", [0, 8])
async def test_a_week_has_seven_days(office: Office, hr: Caller, week_start: int) -> None:
    refused = await chosen(office, hr, week_start)
    assert field_errors(refused) == {("week_start", "out_of_range")}
