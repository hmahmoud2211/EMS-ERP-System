"""Who sees which events, and who may change them (PERMISSIONS §3, D-093)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.calendar.enums import AttendeeResponse, EventVisibility
from app.modules.calendar.permissions import EVENTS_CREATE, EVENTS_MANAGE, VIEW
from app.modules.calendar.tests.support import EVENTS, Agenda
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code

ORGANIZATION, DEPARTMENT, INVITEES = EventVisibility


async def sees(client: httpx.AsyncClient, caller: Caller, event_id: uuid.UUID) -> bool:
    """An event's page and its place in the list always agree."""
    page = await client.get(f"{EVENTS}/{event_id}", headers=caller.headers)
    listed = await client.get(EVENTS, headers=caller.headers)
    assert page.status_code in {200, 404}
    ids = {item["id"] for item in listed.json()["items"]}
    assert (str(event_id) in ids) is (page.status_code == 200)
    return page.status_code == 200


async def changes(client: httpx.AsyncClient, caller: Caller, event_id: uuid.UUID) -> bool:
    """`can_update` says whether the API would accept a change."""
    page = await client.get(f"{EVENTS}/{event_id}", headers=caller.headers)
    version = page.json()["version"]
    response = await client.patch(
        f"{EVENTS}/{event_id}", headers=caller.headers, json={"version": version, "title": "New"}
    )
    if response.status_code != 200:
        assert error_code(response) == (403, "permission_denied")
    assert page.json()["can_update"] is (response.status_code == 200)
    return response.status_code == 200


async def for_each_audience(agenda: Agenda, *invited: Any) -> dict[EventVisibility, uuid.UUID]:
    """A colleague's event for each audience; the department's is the records' one."""
    organizer = await agenda.person()
    department_id = agenda.records.department_id
    return {
        ORGANIZATION: await agenda.event(organizer, *invited, visibility=ORGANIZATION),
        DEPARTMENT: await agenda.event(organizer, *invited, department_id=department_id),
        INVITEES: await agenda.event(organizer, *invited),
    }


async def test_a_person_elsewhere_in_the_company_sees_only_its_own_events(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    other = await agenda.staff.factories.departments.create(
        agenda.session, organization_id=agenda.organization_id
    )
    caller = agenda.caller(await agenda.person(department_id=other.id), VIEW)
    events = await for_each_audience(agenda, await agenda.person())
    assert {each for each, id_ in events.items() if await sees(client, caller, id_)} == {
        ORGANIZATION
    }


async def test_an_organizer_sees_their_own_event_whoever_it_is_for(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer = await agenda.person()
    caller = agenda.caller(organizer, VIEW)
    below = await agenda.staff.department()
    assert await sees(client, caller, await agenda.event(organizer))
    assert await sees(client, caller, await agenda.event(organizer, department_id=below))


@pytest.mark.parametrize("answer", list(AttendeeResponse))
async def test_whoever_is_invited_sees_it_also_after_declining(
    client: httpx.AsyncClient, agenda: Agenda, answer: AttendeeResponse
) -> None:
    other = await agenda.staff.factories.departments.create(
        agenda.session, organization_id=agenda.organization_id
    )
    person = await agenda.person(department_id=other.id)
    caller = agenda.caller(person, VIEW)
    organizer = await agenda.person()
    for values in ({}, {"department_id": agenda.records.department_id}):
        event_id = await agenda.event(organizer, person, answers=[answer], **values)
        assert await sees(client, caller, event_id)
        assert not await changes(client, caller, event_id)


async def test_a_departments_event_reaches_everyone_under_it(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    middle = await agenda.staff.department()
    below, beside = await agenda.staff.department(middle), await agenda.staff.department()
    event_id = await agenda.event(await agenda.person(), department_id=middle)
    expected = {
        middle: True,
        below: True,
        beside: False,
        # The department above: its people aren't in the one the event is for.
        agenda.records.department_id: False,
    }
    for department_id, reached in expected.items():
        caller = agenda.caller(await agenda.person(department_id=department_id), VIEW)
        assert await sees(client, caller, event_id) is reached
    # An account without an employee record here is in no department.
    stranger = Caller(uuid.uuid7(), agenda.organization_id)
    agenda.grants.grant(stranger.user_id, agenda.organization_id, VIEW)
    assert not await sees(client, stranger, event_id)


async def test_a_manager_sees_and_changes_what_the_scope_covers(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    """Never a meeting only its invitees see."""
    managed, other = await agenda.staff.department(), await agenda.staff.department()
    organizer = await agenda.person()
    of_managed = await agenda.event(organizer, department_id=managed)
    of_other = await agenda.event(organizer, department_id=other)
    for_everyone = await agenda.event(organizer, visibility=ORGANIZATION)
    private = await agenda.event(organizer)

    # Their own department is the one above, so only the grant shows them these events.
    over_all = agenda.caller(await agenda.person(), VIEW, EVENTS_MANAGE)
    over_one = agenda.caller(await agenda.person(), VIEW)
    agenda.grants.grant(
        over_one.user_id,
        agenda.organization_id,
        EVENTS_MANAGE,
        scope=DataScope.DEPARTMENT,
        reach=await agenda.department_reach(managed),
    )
    for event_id in (of_managed, of_other, for_everyone):
        assert await sees(client, over_all, event_id)
        assert await changes(client, over_all, event_id)
    assert await sees(client, over_one, of_managed)
    assert await changes(client, over_one, of_managed)
    assert not await sees(client, over_one, of_other)
    # Everybody sees the company's event; changing it takes the whole organization.
    assert await sees(client, over_one, for_everyone)
    assert not await changes(client, over_one, for_everyone)
    for caller in (over_all, over_one):
        assert not await sees(client, caller, private)


async def test_a_manager_invited_to_a_private_meeting_still_cannot_change_it(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    manager = await agenda.person()
    caller = agenda.caller(manager, VIEW, EVENTS_CREATE, EVENTS_MANAGE)
    event_id = await agenda.event(await agenda.person(), manager)
    assert await sees(client, caller, event_id)
    assert not await changes(client, caller, event_id)


async def test_an_organizer_needs_to_hold_the_permission_still(
    client: httpx.AsyncClient, agenda: Agenda
) -> None:
    organizer = await agenda.person()
    event_id = await agenda.event(organizer, visibility=ORGANIZATION)
    caller = agenda.caller(organizer, VIEW)
    assert await sees(client, caller, event_id)
    assert not await changes(client, caller, event_id)
    agenda.caller(organizer, EVENTS_CREATE, scope=DataScope.OWN)
    assert await changes(client, caller, event_id)


async def test_another_organizations_events_are_missing(
    client: httpx.AsyncClient, agenda: Agenda, elsewhere: Agenda
) -> None:
    """Also for somebody who is invited there, while they work in this organization."""
    person = await agenda.person()
    caller = agenda.caller(person, VIEW, EVENTS_CREATE, EVENTS_MANAGE)
    theirs = await elsewhere.event(await elsewhere.person(), person, visibility=ORGANIZATION)
    assert not await sees(client, caller, theirs)
