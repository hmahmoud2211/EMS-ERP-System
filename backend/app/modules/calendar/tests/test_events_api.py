"""Planning, changing, and cancelling events over HTTP (D-093)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.modules.calendar.enums import AttendeeResponse, EventStatus, EventVisibility
from app.modules.calendar.permissions import EVENTS_CREATE, EVENTS_MANAGE, VIEW
from app.modules.calendar.tests.support import EVENTS, Agenda, ahead
from app.modules.organizations.interface import RecordStatus
from app.modules.users.interface import User, UserStatus
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

ORGANIZATION, DEPARTMENT, INVITEES = EventVisibility
ACCEPTED, DECLINED = AttendeeResponse.ACCEPTED, AttendeeResponse.DECLINED


def planned(**values: Any) -> dict[str, Any]:
    starts_at = ahead()
    return {
        "title": "Synthetic meeting",
        "event_type": "meeting",
        "visibility": "invitees",
        "starts_at": starts_at.isoformat(),
        "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
    } | values


def on_dates(first: str, last: str, **values: Any) -> dict[str, Any]:
    dates = {"all_day": True, "starts_on": first, "ends_on": last}
    return planned(starts_at=None, ends_at=None, **dates, **values)


async def create(client: httpx.AsyncClient, caller: Caller, body: dict[str, Any]) -> httpx.Response:
    return await client.post(EVENTS, headers=caller.headers, json=body)


async def change(
    client: httpx.AsyncClient, caller: Caller, event_id: uuid.UUID, **values: Any
) -> httpx.Response:
    return await client.patch(
        f"{EVENTS}/{event_id}", headers=caller.headers, json={"version": 1} | values
    )


async def cancel(
    client: httpx.AsyncClient, caller: Caller, event_id: uuid.UUID, version: int = 1
) -> httpx.Response:
    url = f"{EVENTS}/{event_id}/actions/cancel"
    return await client.post(url, headers=caller.headers, json={"version": version})


async def test_plans_a_meeting_with_people(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, guest, other = await agenda.people(3)
    caller = agenda.caller(organizer, EVENTS_CREATE)
    # Their own id is left out, and somebody named twice is invited once.
    ids = [str(each.user_id) for each in (organizer, guest, other, guest)]
    body = planned(
        description="Synthetic agenda",
        location="Room 1",
        remind_minutes_before=15,
        attendee_user_ids=ids,
        starts_at="2030-03-06T10:00:00+02:00",
        ends_at="2030-03-06T11:30:00+02:00",
    )
    response = await create(client, caller, body)
    assert response.status_code == 201, response.text
    event = response.json()
    assert (event["starts_at"], event["ends_at"]) == (
        "2030-03-06T08:00:00Z",
        "2030-03-06T09:30:00Z",
    )
    assert (event["all_day"], event["starts_on"], event["ends_on"]) == (False, None, None)
    assert event["organizer"]["id"] == str(organizer.user_id)
    assert (event["status"], event["my_response"], event["version"]) == ("scheduled", None, 1)
    assert (event["location"], event["remind_minutes_before"]) == ("Room 1", 15)
    answers = {each["user"]["id"]: each["response"] for each in event["attendees"]}
    assert answers == {str(guest.user_id): "pending", str(other.user_id): "pending"}
    told = await agenda.told(uuid.UUID(event["id"]))
    assert list(told) == ["invited"]
    assert set(told["invited"]["user_ids"]) == set(answers)


@pytest.mark.parametrize(
    ("first", "last", "starts_at", "ends_at"),
    [
        # Cairo is at +02:00 in winter and +03:00 in summer, and changes at midnight: the day the
        # clocks go forward has 23 hours, and the day they go back 25.
        ("2027-01-10", "2027-01-11", "2027-01-09T22:00:00Z", "2027-01-11T22:00:00Z"),
        ("2026-04-24", "2026-04-24", "2026-04-23T22:00:00Z", "2026-04-24T21:00:00Z"),
        ("2026-10-29", "2026-10-29", "2026-10-28T21:00:00Z", "2026-10-29T22:00:00Z"),
    ],
)
async def test_an_all_day_event_covers_its_days_where_the_organization_is(
    client: httpx.AsyncClient, agenda: Agenda, first: str, last: str, starts_at: str, ends_at: str
) -> None:
    caller = agenda.caller(await agenda.person(), EVENTS_CREATE)
    response = await create(client, caller, on_dates(first, last))
    assert response.status_code == 201, response.text
    event = response.json()
    assert (event["all_day"], event["starts_on"], event["ends_on"]) == (True, first, last)
    assert (event["starts_at"], event["ends_at"]) == (starts_at, ends_at)


@pytest.mark.parametrize(
    ("body", "problems"),
    [
        (planned(title="  "), {("title", "too_short")}),
        (planned(starts_at=None), {("starts_at", "required")}),
        (planned(all_day=True), {("starts_on", "required"), ("ends_on", "required")}),
        (planned(starts_on="2027-03-10"), {("starts_on", "unknown_field")}),
        (on_dates("2027-03-10", "2027-03-09"), {("ends_on", "out_of_range")}),
        (on_dates("2027-03-10", "2028-03-11"), {("ends_on", "out_of_range")}),
        (planned(ends_at=ahead(6).isoformat()), {("ends_at", "out_of_range")}),
        (planned(ends_at=ahead(374).isoformat()), {("ends_at", "out_of_range")}),
        (planned(starts_at="2027-03-10T10:00:00"), {("starts_at", "invalid_format")}),
        (planned(remind_minutes_before=20_161), {("remind_minutes_before", "out_of_range")}),
        (planned(event_type="party"), {("event_type", "invalid_choice")}),
        (planned(visibility="department"), {("department_id", "required")}),
        (planned(department_id=str(uuid.uuid7())), {("department_id", "invalid_choice")}),
        (
            planned(visibility="department", department_id=str(uuid.uuid7())),
            {("department_id", "invalid_reference")},
        ),
        (planned(attendee_user_ids=[str(uuid.uuid7())] * 201), {("attendee_user_ids", "too_long")}),
    ],
)
async def test_refuses_an_event_that_makes_no_sense(
    client: httpx.AsyncClient, agenda: Agenda, body: dict[str, Any], problems: set[tuple[str, str]]
) -> None:
    caller = agenda.caller(await agenda.person(), EVENTS_CREATE)
    response = await create(client, caller, body)
    assert error_code(response) == (422, "validation_error")
    assert problems <= field_errors(response)


async def test_invites_only_active_staff_of_the_organization(
    client: httpx.AsyncClient, agenda: Agenda, elsewhere: Agenda
) -> None:
    organizer, colleague, suspended = await agenda.people(3)
    (await agenda.session.get_one(User, suspended.user_id)).status = UserStatus.SUSPENDED
    outsider = await elsewhere.person()
    await agenda.session.commit()
    ids = [organizer.user_id, colleague.user_id, suspended.user_id, outsider.user_id, uuid.uuid7()]
    body = planned(attendee_user_ids=[str(each) for each in ids])
    response = await create(client, agenda.caller(organizer, EVENTS_CREATE), body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {
        (f"attendee_user_ids.{index}", "invalid_reference") for index in (2, 3, 4)
    }


async def test_a_department_of_another_organization_or_a_closed_one(
    client: httpx.AsyncClient, agenda: Agenda, elsewhere: Agenda
) -> None:
    caller = agenda.caller(await agenda.person(), EVENTS_CREATE)
    closed = await agenda.staff.factories.departments.create(
        agenda.session, organization_id=agenda.organization_id, status=RecordStatus.INACTIVE
    )
    await agenda.session.commit()
    for department_id, code in (
        (elsewhere.records.department_id, "invalid_reference"),
        (closed.id, "inactive_reference"),
    ):
        body = planned(visibility="department", department_id=str(department_id))
        assert field_errors(await create(client, caller, body)) == {("department_id", code)}


@pytest.mark.parametrize("scope", ["organization", "department", "own"])
async def test_the_scope_is_the_audience_one_may_address(
    client: httpx.AsyncClient, agenda: Agenda, scope: DataScope
) -> None:
    mine, other = await agenda.staff.department(), await agenda.staff.department()
    person = await agenda.person(department_id=mine)
    in_department = scope == DataScope.DEPARTMENT
    reach = await agenda.department_reach(mine) if in_department else None
    caller = agenda.caller(person, EVENTS_CREATE, scope=DataScope(scope), reach=reach)

    async def allowed(**values: Any) -> bool:
        response = await create(client, caller, planned(**values))
        if response.status_code != 201:
            assert error_code(response) == (403, "permission_denied")
        return response.status_code == 201

    everywhere = scope == DataScope.ORGANIZATION
    assert await allowed()
    assert await allowed(visibility="organization") is everywhere
    assert await allowed(visibility="department", department_id=str(other)) is everywhere
    assert await allowed(visibility="department", department_id=str(mine)) is (
        everywhere or in_department
    )


async def test_a_new_title_asks_nobody_again(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, guest = await agenda.people(2)
    event_id = await agenda.event(organizer, guest, answers=[ACCEPTED])
    event = await agenda.reload(event_id)
    same = event.starts_at.astimezone(UTC).isoformat()
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    response = await change(client, caller, event_id, title="Renamed", starts_at=same)
    assert response.status_code == 200, response.text
    assert (response.json()["title"], response.json()["version"]) == ("Renamed", 2)
    assert await agenda.answers(event_id) == {guest.user_id: "accepted"}
    assert await agenda.told(event_id) == {}


async def test_a_new_time_asks_everyone_again(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, going, absent = await agenda.people(3)
    event_id = await agenda.event(organizer, going, absent, answers=[ACCEPTED, DECLINED])
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    later = (ahead() + timedelta(minutes=30)).isoformat()
    response = await change(client, caller, event_id, starts_at=later)
    assert response.status_code == 200, response.text
    assert response.json()["ends_at"] == (ahead() + timedelta(hours=1)).isoformat().replace(
        "+00:00", "Z"
    )
    assert await agenda.answers(event_id) == {going.user_id: "pending", absent.user_id: "pending"}
    assert [each["responded_at"] for each in response.json()["attendees"]] == [None, None]
    assert await agenda.told(event_id) == {"moved": {"event_id": str(event_id)}}


async def test_a_new_place_is_told_and_keeps_the_answers(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer, guest = await agenda.people(2)
    event_id = await agenda.event(organizer, guest, answers=[ACCEPTED], location="Room 1")
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    await change(client, caller, event_id, location="Room 2")
    assert list(await agenda.told(event_id)) == ["moved"]
    assert await agenda.answers(event_id) == {guest.user_id: "accepted"}


async def test_changes_between_times_and_whole_days(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer = await agenda.person()
    event_id = await agenda.event(organizer)
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    missing = await change(client, caller, event_id, all_day=True, starts_on="2027-03-10")
    assert field_errors(missing) == {("ends_on", "required")}
    wrong = await change(client, caller, event_id, starts_on="2027-03-10")
    assert field_errors(wrong) == {("starts_on", "unknown_field")}
    dates = {"all_day": True, "starts_on": "2027-03-10", "ends_on": "2027-03-11"}
    whole = await change(client, caller, event_id, **dates)
    assert (whole.json()["starts_on"], whole.json()["ends_on"]) == ("2027-03-10", "2027-03-11")
    assert whole.json()["starts_at"] == "2027-03-09T22:00:00Z"
    longer = await change(client, caller, event_id, version=2, ends_on="2027-03-12")
    assert longer.json()["ends_at"] == "2027-03-12T22:00:00Z"
    timed = {"starts_at": "2027-03-10T08:00:00Z", "ends_at": "2027-03-10T09:00:00Z"}
    # The midnights of its days are not times anybody chose.
    half = await change(
        client, caller, event_id, version=3, all_day=False, starts_at=timed["starts_at"]
    )
    assert field_errors(half) == {("ends_at", "required")}
    back = await change(client, caller, event_id, version=3, all_day=False, **timed)
    assert (back.json()["all_day"], back.json()["starts_on"]) == (False, None)
    assert back.json()["starts_at"] == timed["starts_at"]


async def test_replaces_the_people_invited(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, stays, leaves, joins = await agenda.people(4)
    event_id = await agenda.event(organizer, stays, leaves, answers=[ACCEPTED, ACCEPTED])
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    ids = [str(stays.user_id), str(joins.user_id)]
    response = await change(client, caller, event_id, attendee_user_ids=ids)
    assert (response.status_code, response.json()["version"]) == (200, 2)
    assert await agenda.answers(event_id) == {stays.user_id: "accepted", joins.user_id: "pending"}
    told = await agenda.told(event_id)
    assert {kind: payload["user_ids"] for kind, payload in told.items()} == {
        "invited": [str(joins.user_id)],
        "uninvited": [str(leaves.user_id)],
    }


async def test_a_new_time_is_told_only_to_those_still_invited(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer, guest = await agenda.people(2)
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    later = (ahead() + timedelta(minutes=30)).isoformat()
    alone = await agenda.event(organizer)
    await change(client, caller, alone, starts_at=later)
    assert await agenda.told(alone) == {}
    left_out = await agenda.event(organizer, guest)
    response = await change(client, caller, left_out, starts_at=later, attendee_user_ids=[])
    assert response.json()["attendees"] == []
    assert list(await agenda.told(left_out)) == ["uninvited"]


async def test_somebody_who_left_the_company_does_not_stand_in_the_way(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    """Only the people a change adds are checked."""
    organizer, former = await agenda.people(2)
    (await agenda.session.get_one(User, former.user_id)).status = UserStatus.SUSPENDED
    event_id = await agenda.event(organizer, former)
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    ids = [str(former.user_id)]
    response = await change(client, caller, event_id, title="Renamed", attendee_user_ids=ids)
    assert response.status_code == 200, response.text


async def test_a_new_audience_must_be_within_the_scope(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    mine, other = await agenda.staff.department(), await agenda.staff.department()
    organizer = await agenda.person(department_id=mine)
    caller = agenda.caller(organizer, VIEW)
    scope = {"scope": DataScope.DEPARTMENT, "reach": await agenda.department_reach(mine)}
    agenda.caller(organizer, EVENTS_CREATE, **scope)
    event_id = await agenda.event(organizer)
    for values in (
        {"visibility": "organization"},
        {"visibility": "department", "department_id": str(other)},
    ):
        refused = await change(client, caller, event_id, **values)
        assert error_code(refused) == (403, "permission_denied")
    ours = {"visibility": "department", "department_id": str(mine)}
    opened = await change(client, caller, event_id, **ours)
    assert opened.json()["department"]["id"] == str(mine)
    # The department goes with the visibility that needed it, but can't be dropped alone.
    alone = await change(client, caller, event_id, version=2, department_id=None)
    assert field_errors(alone) == {("department_id", "required")}
    closed = await change(client, caller, event_id, version=2, visibility="invitees")
    assert (closed.json()["visibility"], closed.json()["department"]) == ("invitees", None)


async def test_an_audience_that_stays_is_not_checked_again(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    """The organizer's scope shrank, or the department closed: they can still fix the title."""
    organizer = await agenda.person()
    event_id = await agenda.event(organizer, visibility=ORGANIZATION)
    caller = agenda.caller(organizer, VIEW)
    agenda.caller(organizer, EVENTS_CREATE, scope=DataScope.OWN)
    response = await change(client, caller, event_id, title="Renamed", visibility="organization")
    assert response.status_code == 200, response.text


async def test_cancels_for_good(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, guest = await agenda.people(2)
    event_id = await agenda.event(organizer, guest, answers=[ACCEPTED])
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    response = await cancel(client, caller, event_id)
    assert (response.status_code, response.json()["status"]) == (200, "cancelled")
    assert response.json()["can_update"] is False
    assert await agenda.told(event_id) == {"cancelled": {"event_id": str(event_id)}}
    for again in (
        await cancel(client, caller, event_id, version=2),
        await change(client, caller, event_id, version=2, title="Renamed"),
    ):
        assert error_code(again) == (409, "invalid_state_transition")
    # It stays in the calendar of whoever planned for it.
    page = await client.get(EVENTS, headers=agenda.caller(guest, VIEW).headers)
    assert [item["status"] for item in page.json()["items"]] == ["cancelled"]


async def test_what_is_over_is_not_cancelled_and_told_to_nobody(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer, guest, joins = await agenda.people(3)
    event_id = await agenda.event(organizer, guest, starts_at=ahead(-2))
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    assert error_code(await cancel(client, caller, event_id)) == (409, "calendar.event_over")
    # Its notes can still be put right.
    ids = [str(joins.user_id)]
    response = await change(client, caller, event_id, location="Room 2", attendee_user_ids=ids)
    assert response.status_code == 200, response.text
    assert await agenda.told(event_id) == {}


async def test_somebody_changed_it_meanwhile(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer = await agenda.person()
    event_id = await agenda.event(organizer)
    caller = agenda.caller(organizer, VIEW, EVENTS_CREATE)
    for response in (
        await change(client, caller, event_id, version=2, title="Renamed"),
        await cancel(client, caller, event_id, version=2),
    ):
        assert error_code(response) == (409, "version_conflict")


async def test_a_manager_changes_and_cancels_but_never_becomes_the_organizer(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer, manager = await agenda.people(2)
    event_id = await agenda.event(organizer, visibility=ORGANIZATION)
    caller = agenda.caller(manager, VIEW, EVENTS_MANAGE)
    changed = await change(client, caller, event_id, title="Renamed")
    assert changed.json()["organizer"]["id"] == str(organizer.user_id)
    assert (await cancel(client, caller, event_id, version=2)).status_code == 200


async def answer(
    client: httpx.AsyncClient, caller: Caller, event_id: uuid.UUID, response: str = "accepted"
) -> httpx.Response:
    url = f"{EVENTS}/{event_id}/actions/respond"
    return await client.post(url, headers=caller.headers, json={"response": response})


async def test_the_invited_answer_and_change_their_minds(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer, other, guest = await agenda.people(3)
    event_id = await agenda.event(organizer, other, guest)
    caller = agenda.caller(guest, VIEW)
    for response in ("accepted", "declined"):
        body = (await answer(client, caller, event_id, response)).json()
        # Not a change of the event: whoever is editing it keeps the version they read.
        assert (body["my_response"], body["version"]) == (response, 1)
        assert await agenda.answers(event_id) == {
            guest.user_id: response,
            other.user_id: "pending",
        }
    [mine] = [each for each in body["attendees"] if each["user"]["id"] == str(guest.user_id)]
    assert datetime.fromisoformat(mine["responded_at"]).date() == datetime.now(UTC).date()
    back = await answer(client, caller, event_id, "pending")
    assert error_code(back) == (422, "validation_error")


async def test_who_and_when_cannot_answer(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, guest, other = await agenda.people(3)
    caller = agenda.caller(guest, VIEW)
    not_invited = await agenda.event(organizer, other, visibility=ORGANIZATION)
    over = await agenda.event(organizer, guest, starts_at=ahead(-2))
    cancelled = await agenda.event(organizer, guest, status=EventStatus.CANCELLED)
    unseen = await agenda.event(organizer)
    expected = {
        not_invited: (403, "permission_denied"),
        over: (409, "calendar.event_over"),
        cancelled: (409, "invalid_state_transition"),
        unseen: (404, "not_found"),
    }
    for event_id, error in expected.items():
        assert error_code(await answer(client, caller, event_id)) == error
    # Planning it is the organizer's answer.
    own = agenda.caller(organizer, VIEW)
    assert error_code(await answer(client, own, not_invited)) == (403, "permission_denied")


async def test_lists_a_window_of_the_calendar(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer = await agenda.person()
    caller = agenda.caller(organizer, VIEW)
    march = {"ends_at__gte": "2027-03-01T00:00:00Z", "starts_at__lt": "2027-04-01T00:00:00Z"}
    at = {
        "over the start": (datetime(2027, 2, 27, tzinfo=UTC), 3),
        "before": (datetime(2027, 2, 10, tzinfo=UTC), 3),
        "inside": (datetime(2027, 3, 10, tzinfo=UTC), 1),
        "over the end": (datetime(2027, 3, 31, tzinfo=UTC), 2),
        "after": (datetime(2027, 4, 1, tzinfo=UTC), 1),
    }
    for title, (starts_at, days) in at.items():
        ends_at = starts_at + timedelta(days=days)
        await agenda.event(organizer, title=title, starts_at=starts_at, ends_at=ends_at)
    page = await client.get(EVENTS, headers=caller.headers, params=march)
    titles = [item["title"] for item in page.json()["items"]]
    assert titles == ["over the start", "inside", "over the end"]


async def test_filters_and_searches(client: httpx.AsyncClient, agenda: Agenda) -> None:
    organizer, guest = await agenda.people(2)
    department_id = agenda.records.department_id
    events = {
        "company": await agenda.event(
            organizer, title="Open day", event_type="company", visibility=ORGANIZATION
        ),
        "department": await agenda.event(organizer, location="North", department_id=department_id),
        "private": await agenda.event(
            organizer, guest, answers=[DECLINED], status=EventStatus.CANCELLED
        ),
        "own": await agenda.event(guest),
    }
    caller = agenda.caller(guest, VIEW)

    async def found(**params: str) -> set[str]:
        page = await client.get(EVENTS, headers=caller.headers, params=params)
        assert page.status_code == 200, page.text
        names = {str(event_id): name for name, event_id in events.items()}
        return {names[item["id"]] for item in page.json()["items"]}

    assert await found() == set(events)
    assert await found(event_type="company") == {"company"}
    assert await found(visibility="invitees") == {"private", "own"}
    assert await found(status="cancelled") == {"private"}
    assert await found(department_id=str(department_id)) == {"department"}
    assert await found(organizer_user_id=str(guest.user_id)) == {"own"}
    assert await found(q="open") == {"company"}
    assert await found(q="north") == {"department"}
    page = await client.get(EVENTS, headers=caller.headers)
    answers = {item["id"]: item["my_response"] for item in page.json()["items"]}
    assert answers == {
        str(event_id): "declined" if name == "private" else None
        for name, event_id in events.items()
    }


def test_the_longest_event_is_a_leap_year() -> None:
    """The bound the tests above go past by a day."""
    assert date(2028, 3, 10) - date(2027, 3, 10) == timedelta(days=366)
