"""Work calendars over HTTP: the week, the branches, and the default one (D-093)."""

import uuid
from datetime import date
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select

from app.modules.calendar.models import PublicHoliday, WorkCalendarBranch, WorkCalendarDay
from app.modules.calendar.permissions import VIEW, WORK_CALENDARS_MANAGE
from app.modules.calendar.tests.support import CALENDARS, WEEK, Agenda, hours
from app.modules.organizations.interface import RecordStatus
from app.shared.services.locks import lock_key
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.locks import held_advisory_locks


@pytest.fixture
async def admin(agenda: Agenda) -> Caller:
    return agenda.caller(await agenda.person(), VIEW, WORK_CALENDARS_MANAGE)


async def created(client: httpx.AsyncClient, admin: Caller, **values: Any) -> dict[str, Any]:
    payload = {"name_en": "Synthetic calendar", "days": hours()} | values
    response = await client.post(CALENDARS, headers=admin.headers, json=payload)
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def patched(
    client: httpx.AsyncClient, admin: Caller, calendar_id: object, **values: Any
) -> httpx.Response:
    return await client.patch(
        f"{CALENDARS}/{calendar_id}", headers=admin.headers, json={"version": 1} | values
    )


async def test_the_first_calendar_is_the_default(client: httpx.AsyncClient, admin: Caller) -> None:
    first = await created(client, admin, name_ar="تقويم تجريبي")
    second = await created(client, admin, timezone="Asia/Riyadh")
    assert (first["is_default"], second["is_default"]) == (True, False)
    assert (first["name_ar"], first["timezone"]) == ("تقويم تجريبي", None)
    assert second["timezone"] == "Asia/Riyadh"
    # Monday first, whatever the order they were sent in.
    assert [day["weekday"] for day in first["days"]] == sorted(WEEK)
    assert first["days"][0] == {"weekday": 1, "start_time": "09:00", "end_time": "17:00"}
    page = await client.get(CALENDARS, headers=admin.headers, params={"is_default": "true"})
    assert [item["id"] for item in page.json()["items"]] == [first["id"]]


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"name_en": None}, ("name_en", "required")),
        ({"days": []}, ("days", "too_short")),
        ({"days": hours((1, 1))}, ("days.1.weekday", "not_unique")),
        ({"days": hours((8,))}, ("days.0.weekday", "out_of_range")),
        ({"days": hours((0,))}, ("days.0.weekday", "out_of_range")),
        ({"days": hours((1,), "17:00", "09:00")}, ("days.0.end_time", "out_of_range")),
        ({"days": hours((1,), "09:00", "09:00")}, ("days.0.end_time", "out_of_range")),
        ({"days": hours((1,), "9:00")}, ("days.0.start_time", "invalid_format")),
        ({"days": hours((1,), "09:00", "24:00")}, ("days.0.end_time", "invalid_format")),
        ({"timezone": "Cairo"}, ("timezone", "invalid_format")),
    ],
)
async def test_refuses_a_calendar_that_makes_no_sense(
    client: httpx.AsyncClient, admin: Caller, values: dict[str, Any], problem: tuple[str, str]
) -> None:
    payload = {"name_en": "Synthetic calendar", "days": hours()} | values
    response = await client.post(CALENDARS, headers=admin.headers, json=payload)
    assert error_code(response) == (422, "validation_error")
    assert problem in field_errors(response)


async def test_a_change_replaces_the_week(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    calendar_id = await agenda.work_calendar()
    days = [*hours((1, 2)), *hours((6,), "10:00", "14:30")]
    days[0]["end_time"] = "16:00"
    response = await patched(client, admin, calendar_id, days=days)
    assert response.status_code == 200, response.text
    assert response.json()["days"] == days
    assert response.json()["version"] == 2
    renamed = await patched(client, admin, calendar_id, version=2, name_en="Renamed")
    assert (renamed.json()["name_en"], renamed.json()["days"]) == ("Renamed", days)


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"name_en": None}, ("name_en", "required")),
        ({"days": hours((1, 1))}, ("days.1.weekday", "not_unique")),
        ({"days": None}, ("days", "required")),
        ({"branch_ids": None}, ("branch_ids", "required")),
        ({"is_default": True}, ("is_default", "unknown_field")),
    ],
)
async def test_refuses_a_change_that_makes_no_sense(
    client: httpx.AsyncClient,
    admin: Caller,
    agenda: Agenda,
    values: dict[str, Any],
    problem: tuple[str, str],
) -> None:
    response = await patched(client, admin, await agenda.work_calendar(), **values)
    assert error_code(response) == (422, "validation_error")
    assert problem in field_errors(response)


async def test_a_branch_uses_one_calendar(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    first, second = await agenda.branch(), await agenda.branch()
    calendar = await created(client, admin, branch_ids=[str(first), str(first)])
    assert [branch["id"] for branch in calendar["branches"]] == [str(first)]
    other_id = await agenda.work_calendar(branches=[second])
    taken = await patched(client, admin, other_id, branch_ids=[str(second), str(first)])
    assert error_code(taken) == (409, "duplicate_record")
    assert field_errors(taken) == {("branch_ids.1", "not_unique")}
    freed = await patched(client, admin, calendar["id"], branch_ids=[])
    assert (freed.json()["branches"], freed.json()["version"]) == ([], 2)
    moved = await patched(client, admin, other_id, branch_ids=[str(first)])
    assert [branch["id"] for branch in moved.json()["branches"]] == [str(first)]


async def test_names_only_its_own_active_branches(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, elsewhere: Agenda
) -> None:
    closed = await agenda.branch(status=RecordStatus.INACTIVE)
    ids = [str(closed), str(elsewhere.records.branch_id), str(uuid.uuid7())]
    payload = {"name_en": "Synthetic calendar", "days": hours(), "branch_ids": ids}
    response = await client.post(CALENDARS, headers=admin.headers, json=payload)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {
        ("branch_ids.0", "inactive_reference"),
        ("branch_ids.1", "invalid_reference"),
        ("branch_ids.2", "invalid_reference"),
    }


async def test_a_branch_closed_since_stays_where_it_was(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    """Only the branches a change adds are checked, so the others don't stand in its way."""
    closed, added = await agenda.branch(status=RecordStatus.INACTIVE), await agenda.branch()
    calendar_id = await agenda.work_calendar(branches=[closed])
    response = await patched(client, admin, calendar_id, branch_ids=[str(closed), str(added)])
    assert response.status_code == 200, response.text
    assert len(response.json()["branches"]) == 2


async def test_the_default_moves_to_another_calendar(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    former, next_one = await agenda.work_calendar(is_default=True), await agenda.work_calendar()
    action = f"{CALENDARS}/{next_one}/actions/make-default"
    moved = await client.post(action, headers=admin.headers, json={"version": 1})
    assert (moved.status_code, moved.json()["is_default"]) == (200, True)
    page = await client.get(CALENDARS, headers=admin.headers)
    defaults = {item["id"]: item["is_default"] for item in page.json()["items"]}
    assert defaults == {str(former): False, str(next_one): True}
    again = await client.post(action, headers=admin.headers, json={"version": 2})
    assert error_code(again) == (409, "invalid_state_transition")


async def test_deletes_a_calendar_with_its_parts_but_never_the_default(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    default = await agenda.work_calendar(is_default=True)
    refused = await client.delete(f"{CALENDARS}/{default}", headers=admin.headers)
    assert error_code(refused) == (409, "calendar.default_calendar")
    spare = await agenda.work_calendar(branches=[agenda.records.branch_id])
    await agenda.holiday(spare, date(2027, 3, 10))
    response = await client.delete(f"{CALENDARS}/{spare}", headers=admin.headers)
    assert response.status_code == 204
    for model in (WorkCalendarDay, WorkCalendarBranch, PublicHoliday):
        statement = select(func.count()).select_from(model).where(model.work_calendar_id == spare)
        assert (await agenda.session.execute(statement)).scalar_one() == 0, model


@pytest.mark.parametrize("action", ["change", "make-default"])
async def test_somebody_changed_it_meanwhile(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda, action: str
) -> None:
    calendar_id = await agenda.work_calendar()
    if action == "change":
        response = await patched(client, admin, calendar_id, version=2, name_en="Renamed")
    else:
        url = f"{CALENDARS}/{calendar_id}/actions/make-default"
        response = await client.post(url, headers=admin.headers, json={"version": 2})
    assert error_code(response) == (409, "version_conflict")


async def test_changes_run_one_at_a_time(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    key = lock_key("calendar.work_calendars", agenda.organization_id)
    assert key not in await held_advisory_locks(agenda.session)
    await created(client, admin)
    assert key in await held_advisory_locks(agenda.session)


async def test_searches_by_either_name(
    client: httpx.AsyncClient, admin: Caller, agenda: Agenda
) -> None:
    wanted = await agenda.work_calendar(name_en="Site calendar", name_ar="تقويم الموقع")
    await agenda.work_calendar()
    for text in ("site", "الموقع"):
        page = await client.get(CALENDARS, headers=admin.headers, params={"q": text})
        assert [item["id"] for item in page.json()["items"]] == [str(wanted)]
