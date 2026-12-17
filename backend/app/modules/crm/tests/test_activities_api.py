"""Calls, meetings, and follow-ups (D-122)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.modules.crm.models import CrmActivity
from app.modules.crm.permissions import ACTIVITIES_MANAGE, VIEW
from app.modules.crm.tests.support import ACTIVITIES, LONG_AGO, SalesOffice, listed, reach_of
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

NEXT_WEEK = (datetime.now(UTC) + timedelta(days=7)).replace(microsecond=0)
CALL: dict[str, Any] = {
    "kind": "call",
    "subject": "Ask about the pumps",
    "scheduled_at": NEXT_WEEK.isoformat(),
}


async def plan(client: httpx.AsyncClient, caller: Caller, **values: Any) -> httpx.Response:
    return await client.post(ACTIVITIES, json=CALL | values, headers=caller.headers)


async def test_plans_a_call_with_a_customers_contact(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer_id = await office.customer(await office.person())
    contact_id = await office.contact(customer_id, phone="0100 000 0005")
    response = await plan(
        client,
        manager,
        customer_id=str(customer_id),
        contact_id=str(contact_id),
        notes="About the offer.",
        remind_minutes_before=30,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["status"], body["done_at"], body["remind_minutes_before"]) == ("planned", None, 30)
    assert (body["customer"]["id"], body["contact"]["phone"]) == (str(customer_id), "0100 000 0005")
    assert (body["owner"]["id"], body["created_by"]["id"]) == (str(manager.user_id),) * 2
    assert body["can_change"] is True
    read = await client.get(f"{ACTIVITIES}/{body['id']}", headers=manager.headers)
    assert read.json() == body


async def test_an_opportunitys_is_its_customers_too(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    owner = await office.person()
    customer_id, lead_id = await office.customer(owner), await office.lead(owner)
    opportunity_id = await office.opportunity(owner, customer_id=customer_id, lead_id=lead_id)
    body = (await plan(client, manager, opportunity_id=str(opportunity_id))).json()
    assert (body["customer"]["id"], body["lead"]["id"], body["opportunity"]["id"]) == (
        *(str(customer_id), str(lead_id)),
        str(opportunity_id),
    )
    activity_id = uuid.UUID(body["id"])
    for name, record_id in (
        ("customer_id", customer_id),
        ("lead_id", lead_id),
        ("opportunity_id", opportunity_id),
    ):
        params = {name: str(record_id)}
        assert await listed(client, manager, ACTIVITIES, **params) == [activity_id]


async def test_is_about_one_thing_that_the_caller_sees(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    owner = await office.person()
    customer_id = str(await office.customer(owner))
    lead_id = str(await office.lead(owner))
    theirs = str(await office.contact(await office.customer(owner)))
    cases: list[tuple[dict[str, Any], tuple[str, str]]] = [
        ({}, ("customer_id", "required")),
        ({"customer_id": customer_id, "lead_id": lead_id}, ("lead_id", "invalid_reference")),
        ({"customer_id": str(uuid.uuid7())}, ("customer_id", "invalid_reference")),
        ({"lead_id": str(uuid.uuid7())}, ("lead_id", "invalid_reference")),
        ({"opportunity_id": str(uuid.uuid7())}, ("opportunity_id", "invalid_reference")),
        ({"customer_id": customer_id, "contact_id": theirs}, ("contact_id", "invalid_reference")),
        ({"lead_id": lead_id, "contact_id": theirs}, ("contact_id", "invalid_reference")),
        ({"customer_id": customer_id, "done": True}, ("scheduled_at", "out_of_range")),
        ({"customer_id": customer_id, "kind": "note"}, ("scheduled_at", "out_of_range")),
        (
            {"customer_id": customer_id, "remind_minutes_before": 20161},
            ("remind_minutes_before", "out_of_range"),
        ),
    ]
    for values, problem in cases:
        assert field_errors(await plan(client, manager, **values)) == {problem}, values


async def test_writes_down_what_took_place(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer_id = str(await office.customer(await office.person()))
    past = {"customer_id": customer_id, "scheduled_at": LONG_AGO.isoformat()}
    call = (await plan(client, manager, **past, done=True, result="They will think.")).json()
    assert (call["status"], call["result"]) == ("done", "They will think.")
    assert call["done_at"] is not None
    # A note is about what is known already.
    note = (await plan(client, manager, **past, kind="note")).json()
    assert note["status"] == "done"


async def test_is_done_and_planned_again(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    activity_id = await office.activity(await office.person(), scheduled_at=NEXT_WEEK)
    url = f"{ACTIVITIES}/{activity_id}"

    async def act(action: str, **body: Any) -> httpx.Response:
        return await client.post(f"{url}/actions/{action}", json=body, headers=manager.headers)

    done = (await act("complete", version=1, result="Agreed")).json()
    assert (done["status"], done["result"]) == ("done", "Agreed")
    assert error_code(await act("complete", version=2)) == (409, "invalid_state_transition")
    again = (await act("reopen", version=2)).json()
    assert (again["status"], again["done_at"], again["result"]) == ("planned", None, "Agreed")
    assert (await act("complete", version=3)).json()["result"] == "Agreed"
    ahead = {"version": 4, "scheduled_at": NEXT_WEEK.isoformat()}
    moved = await client.patch(url, json=ahead, headers=manager.headers)
    assert field_errors(moved) == {("scheduled_at", "out_of_range")}


async def test_changes_and_deletes_one(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    activity_id = await office.activity(await office.person())
    url = f"{ACTIVITIES}/{activity_id}"
    changes = {"version": 1, "kind": "visit", "scheduled_at": NEXT_WEEK.isoformat()}
    changed = await client.patch(url, json=changes, headers=manager.headers)
    body = changed.json()
    assert (body["kind"], datetime.fromisoformat(body["scheduled_at"])) == ("visit", NEXT_WEEK)
    theirs = await office.contact(await office.customer(await office.person()))
    wrong = {"version": 2, "contact_id": str(theirs)}
    refused = await client.patch(url, json=wrong, headers=manager.headers)
    assert field_errors(refused) == {("contact_id", "invalid_reference")}
    assert (await client.delete(url, headers=manager.headers)).status_code == 204
    assert await office.all(CrmActivity) == []


async def test_lists_a_window_of_the_calendar(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner, other = await office.person(), await office.person()
    first = await office.activity(owner, scheduled_at=NEXT_WEEK)
    done = {"status": "done", "done_at": LONG_AGO}
    second = await office.activity(other, kind="meeting", subject="Zeta", **done)
    window = {
        "scheduled_at__gte": LONG_AGO.isoformat(),
        "scheduled_at__lt": NEXT_WEEK.isoformat(),
    }
    expected: list[tuple[dict[str, str], list[uuid.UUID]]] = [
        ({}, [first, second]),
        ({"sort": "scheduled_at"}, [second, first]),
        ({"status": "planned"}, [first]),
        ({"kind": "meeting"}, [second]),
        ({"owner_user_id": str(other.user_id)}, [second]),
        ({"q": "zet"}, [second]),
        (window, [second]),
    ]
    for params, ids in expected:
        assert await listed(client, reader, ACTIVITIES, **params) == ids, params


async def test_whoever_sees_what_it_is_about_reads_it(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    """And so does whoever does it. Changing it takes a permission over that person."""
    engineer, colleague, stranger = [await office.person() for _ in range(3)]
    customer_id = await office.customer(engineer)
    theirs = await office.activity(colleague, customer_id=customer_id)
    asked = await office.activity(engineer, customer_id=await office.customer(colleague))
    await office.activity(stranger)
    codes = (VIEW, ACTIVITIES_MANAGE)
    caller = office.caller(engineer, *codes, over=reach_of(engineer))
    assert set(await listed(client, caller, ACTIVITIES)) == {theirs, asked}
    for activity_id, may in ((theirs, False), (asked, True)):
        url = f"{ACTIVITIES}/{activity_id}"
        body = (await client.get(url, headers=caller.headers)).json()
        assert body["can_change"] is may
        changed = await client.patch(
            url, json={"version": 1, "subject": "X"}, headers=caller.headers
        )
        assert changed.status_code == (200 if may else 403)
    manager_only = office.caller(stranger, ACTIVITIES_MANAGE)
    response = await client.get(ACTIVITIES, headers=manager_only.headers)
    assert error_code(response) == (403, "permission_denied")
