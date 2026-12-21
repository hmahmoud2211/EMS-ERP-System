"""A tender's deadlines (D-129): added and changed while it is pending, the submission deadline in
step with the tender, and every tender's in one list."""

import uuid
from datetime import UTC, datetime
from typing import Any

import httpx

from app.modules.sales.tests.support import reach_of
from app.modules.tenders.enums import TenderStatus
from app.modules.tenders.permissions import VIEW
from app.modules.tenders.tests.support import DEADLINES, TENDERS, Tendering, soon
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def deadlines_of(tender_id: uuid.UUID) -> str:
    return f"{TENDERS}/{tender_id}/deadlines"


async def add(
    client: httpx.AsyncClient, caller: Caller, tender_id: uuid.UUID, **body: Any
) -> httpx.Response:
    body = {"kind": "site_visit", "due_at": soon(5).isoformat()} | body
    return await client.post(deadlines_of(tender_id), json=body, headers=caller.headers)


async def test_adds_and_changes_deadlines_while_it_is_pending(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person())
    added = await add(client, manager, tender_id, remind_minutes_before=120)
    assert added.status_code == 201, added.text
    assert (added.json()["kind"], added.json()["version"]) == ("site_visit", 1)
    # Each change moves the tender's version on.
    assert (await tendering.reload(tender_id)).version == 2
    twice = await add(client, manager, tender_id, kind="submission")
    assert field_errors(twice) == {("kind", "invalid_choice")}
    unnamed = await add(client, manager, tender_id, kind="other")
    assert field_errors(unnamed) == {("title", "required")}

    url = f"{deadlines_of(tender_id)}/{added.json()['id']}"
    later = soon(6)
    moved = await client.patch(
        url, json={"version": 1, "due_at": later.isoformat()}, headers=manager.headers
    )
    assert datetime.fromisoformat(moved.json()["due_at"]) == later
    renamed = await client.patch(
        url, json={"version": 2, "kind": "submission"}, headers=manager.headers
    )
    assert field_errors(renamed) == {("kind", "invalid_choice")}
    removed = await client.delete(url, headers=manager.headers)
    assert removed.status_code == 204, removed.text
    read = await client.get(f"{TENDERS}/{tender_id}", headers=manager.headers)
    assert [each["kind"] for each in read.json()["deadlines"]] == ["submission"]


async def test_the_submission_deadline_stays_in_step_with_the_tender(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person())
    [submission] = await tendering.deadlines(tender_id)
    url = f"{deadlines_of(tender_id)}/{submission.id}"
    later = soon(21)
    moved = await client.patch(
        url, json={"version": 1, "due_at": later.isoformat()}, headers=manager.headers
    )
    assert moved.status_code == 200, moved.text
    assert (await tendering.reload(tender_id)).submission_due_at == later
    kept = await client.delete(url, headers=manager.headers)
    assert error_code(kept) == (409, "tenders.deadline_required")

    handed_in = await tendering.tender(await tendering.person(), TenderStatus.SUBMITTED)
    [its_submission] = await tendering.deadlines(handed_in)
    refused = await client.patch(
        f"{deadlines_of(handed_in)}/{its_submission.id}",
        json={"version": 1, "due_at": soon(30).isoformat()},
        headers=manager.headers,
    )
    assert error_code(refused) == (409, "tenders.tender_closed")
    # The bids are opened once it was handed in.
    opening = await add(client, manager, handed_in, kind="bid_opening")
    assert opening.status_code == 201, opening.text


async def test_a_closed_tender_keeps_its_deadlines(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person(), TenderStatus.AWARDED)
    refused = await add(client, manager, tender_id)
    assert error_code(refused) == (409, "tenders.tender_closed")


async def test_lists_the_deadlines_of_the_tenders_the_caller_sees(
    client: httpx.AsyncClient, tendering: Tendering
) -> None:
    engineer, colleague = await tendering.person(), await tendering.person()
    mine = await tendering.tender(engineer, submission_due_at=soon(10))
    visit = await tendering.deadline(mine, due_at=soon(3))
    await tendering.tender(colleague, submission_due_at=soon(4))
    caller = tendering.caller(engineer, VIEW, over=reach_of(engineer))
    now = datetime.now(UTC).isoformat()
    response = await client.get(DEADLINES, params={"due_at__gte": now}, headers=caller.headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["kind"] for item in items] == ["site_visit", "submission"]
    assert items[0]["id"] == str(visit)
    assert {item["tender"]["id"] for item in items} == {str(mine)}
