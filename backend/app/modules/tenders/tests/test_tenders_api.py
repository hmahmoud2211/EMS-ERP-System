"""Tenders (D-129): opening one, its offers, handing it in, its outcome, and deleting one."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from app.modules.tenders.enums import TenderStatus
from app.modules.tenders.tests.support import LINKS, TENDERS, Tendering, soon
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def change(
    client: httpx.AsyncClient,
    tendering: Tendering,
    caller: Caller,
    tender_id: uuid.UUID,
    **body: Any,
) -> httpx.Response:
    version = (await tendering.reload(tender_id)).version
    return await client.patch(
        f"{TENDERS}/{tender_id}", json={"version": version} | body, headers=caller.headers
    )


async def act(
    client: httpx.AsyncClient,
    tendering: Tendering,
    caller: Caller,
    tender_id: uuid.UUID,
    action: str,
    **body: Any,
) -> httpx.Response:
    version = (await tendering.reload(tender_id)).version
    headers = caller.headers
    if action == "award":
        headers = headers | {"Idempotency-Key": str(uuid.uuid7())}
    return await client.post(
        f"{TENDERS}/{tender_id}/actions/{action}",
        json={"version": version} | body,
        headers=headers,
    )


async def test_opens_a_tender_with_its_submission_deadline(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    due_at = soon()
    body = {
        "kind": "public_tender",
        "customer_id": str(await tendering.office.customer(owner)),
        "title": "Synthetic pumping station SCADA",
        "reference": "SYN-RFP-001",
        "currency_code": "EGP",
        "estimated_value": "2500000",
        "submission_due_at": due_at.isoformat(),
        "submission_remind_minutes_before": 1440,
    }
    response = await client.post(TENDERS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    tender = response.json()
    assert response.headers["location"].endswith(f"/tenders/{tender['id']}")
    assert tender["number"].startswith("TND-")
    assert (tender["status"], tender["version"]) == ("open", 1)
    assert tender["estimated_value"] == {"amount": "2500000.0000", "currency": "EGP"}
    assert (tender["needs_technical_offer"], tender["needs_commercial_offer"]) == (True, True)
    [deadline] = tender["deadlines"]
    assert (deadline["kind"], deadline["remind_minutes_before"]) == ("submission", 1440)
    assert datetime.fromisoformat(deadline["due_at"]) == due_at
    assert (tender["can_update"], tender["can_delete"], tender["can_submit"]) == (True,) * 3

    neither = body | {"needs_technical_offer": False, "needs_commercial_offer": False}
    refused = await client.post(TENDERS, json=neither, headers=manager.headers)
    assert field_errors(refused) == {("needs_commercial_offer", "required")}


async def test_moves_the_submission_deadline_with_the_tender(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person())
    later = soon(30)
    response = await change(
        client, tendering, manager, tender_id, submission_due_at=later.isoformat()
    )
    assert response.status_code == 200, response.text
    assert response.json()["version"] == 2
    [deadline] = await tendering.deadlines(tender_id)
    assert deadline.due_at == later


async def test_a_handed_in_tender_changes_only_its_owner(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person(), TenderStatus.SUBMITTED)
    renamed = await change(client, tendering, manager, tender_id, title="Synthetic renamed")
    assert error_code(renamed) == (409, "tenders.tender_closed")
    colleague = await tendering.person()
    handed = await change(
        client, tendering, manager, tender_id, owner_user_id=str(colleague.user_id)
    )
    assert handed.status_code == 200, handed.text
    assert handed.json()["owner"]["id"] == str(colleague.user_id)


async def test_the_commercial_offer_is_a_quotation_to_the_issuer(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    customer_id = await tendering.office.customer(owner)
    tender_id = await tendering.tender(owner, customer_id=customer_id)
    other_id = await tendering.tender(owner, customer_id=customer_id)
    someone_elses = await tendering.quoting.quotation(owner)
    refused = await change(client, tendering, manager, tender_id, quotation_id=str(someone_elses))
    assert field_errors(refused) == {("quotation_id", "invalid_reference")}

    quotation_id = await tendering.quoting.quotation(owner, customer_id=customer_id)
    offered = await change(client, tendering, manager, tender_id, quotation_id=str(quotation_id))
    assert offered.status_code == 200, offered.text
    offer = offered.json()["commercial_offer"]
    assert (offer["id"], offer["status"], offer["revision_no"]) == (str(quotation_id), "draft", 1)
    assert offer["total"] == {"amount": "1000.0000", "currency": "EGP"}
    twice = await change(client, tendering, manager, other_id, quotation_id=str(quotation_id))
    assert field_errors(twice) == {("quotation_id", "not_unique")}


async def test_the_technical_offer_is_one_of_its_own_documents(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    tender_id, other_id = await tendering.tender(owner), await tendering.tender(owner)
    theirs = await tendering.link(other_id, owner)
    refused = await change(client, tendering, manager, tender_id, technical_link_id=str(theirs))
    assert field_errors(refused) == {("technical_link_id", "invalid_reference")}
    link_id = await tendering.link(tender_id, owner)
    chosen = await change(client, tendering, manager, tender_id, technical_link_id=str(link_id))
    assert chosen.json()["technical_link_id"] == str(link_id)

    # Taking the document off the tender leaves it without a technical offer.
    remover = await tendering.person()
    tendering.caller(remover, "tenders.view", "tenders.documents.manage")
    removing = tendering.caller(remover, "documents.view")
    removed = await client.delete(f"{LINKS}/{link_id}", headers=removing.headers)
    assert removed.status_code == 204, removed.text
    assert (await tendering.reload(tender_id)).technical_link_id is None


async def test_hands_in_with_the_offers_it_asks_for(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    customer_id = await tendering.office.customer(owner)
    tender_id = await tendering.tender(owner, customer_id=customer_id, needs_technical_offer=True)
    missing = await act(client, tendering, manager, tender_id, "submit")
    assert error_code(missing) == (409, "tenders.offer_missing")
    assert field_errors(missing) == {
        ("technical_link_id", "required"),
        ("quotation_id", "required"),
    }
    draft = await tendering.quoting.quotation(owner, customer_id=customer_id)
    link_id = await tendering.link(tender_id, owner)
    offers = {"quotation_id": str(draft), "technical_link_id": str(link_id)}
    assert (await change(client, tendering, manager, tender_id, **offers)).status_code == 200
    unapproved = await act(client, tendering, manager, tender_id, "submit")
    assert error_code(unapproved) == (409, "tenders.offer_unapproved")

    approved = await tendering.quoting.quotation(owner, "approved", customer_id=customer_id)
    await change(client, tendering, manager, tender_id, quotation_id=str(approved))
    handed_in = await act(client, tendering, manager, tender_id, "submit")
    assert handed_in.status_code == 200, handed_in.text
    tender = handed_in.json()
    assert (tender["status"], tender["submitted_revision_no"]) == ("submitted", 1)
    assert tender["submitted_at"] is not None


async def test_hands_in_only_by_the_deadline(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    customer_id = await tendering.office.customer(owner)
    quotation_id = await tendering.quoting.quotation(owner, "sent", customer_id=customer_id)
    past = datetime.now(UTC) - timedelta(hours=2)
    late = await tendering.tender(
        owner, customer_id=customer_id, quotation_id=quotation_id, submission_due_at=past
    )
    response = await act(client, tendering, manager, late, "submit")
    assert error_code(response) == (409, "tenders.deadline_passed")
    # Written down afterwards, for a time it was handed in by.
    in_time = (past - timedelta(hours=1)).isoformat()
    recorded = await act(client, tendering, manager, late, "submit", submitted_at=in_time)
    assert recorded.status_code == 200, recorded.text
    ahead = await tendering.tender(owner)
    future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    refused = await act(client, tendering, manager, ahead, "submit", submitted_at=future)
    assert field_errors(refused) == {("submitted_at", "out_of_range")}


async def test_writes_down_the_award(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    tender_id = await tendering.tender(await tendering.person(), TenderStatus.SUBMITTED)
    url = f"{TENDERS}/{tender_id}/actions/award"
    body = {"version": 1, "awarded_value": "980000.50", "note": "Synthetic award letter"}
    unkeyed = await client.post(url, json=body, headers=manager.headers)
    assert field_errors(unkeyed) == {("Idempotency-Key", "required")}
    yesterday = (datetime.now(UTC) - timedelta(days=2)).date().isoformat()
    early = await act(
        client, tendering, manager, tender_id, "award", awarded_value="1", outcome_on=yesterday
    )
    assert field_errors(early) == {("outcome_on", "out_of_range")}
    awarded = await act(client, tendering, manager, tender_id, "award", awarded_value="980000.50")
    assert awarded.status_code == 200, awarded.text
    tender = awarded.json()
    assert tender["status"] == "awarded"
    assert tender["awarded_value"] == {"amount": "980000.5000", "currency": "EGP"}
    assert tender["outcome_on"] == datetime.now(UTC).date().isoformat()
    again = await act(client, tendering, manager, tender_id, "lose")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_declines_cancels_and_loses(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    no_bid = await tendering.tender(owner)
    unexplained = await act(client, tendering, manager, no_bid, "decline")
    assert field_errors(unexplained) == {("note", "required")}
    declined = await act(
        client, tendering, manager, no_bid, "decline", note="Synthetic: no capacity"
    )
    assert (declined.json()["status"], declined.json()["outcome_note"]) == (
        "declined",
        "Synthetic: no capacity",
    )
    assert error_code(await act(client, tendering, manager, no_bid, "lose")) == (
        409,
        "invalid_state_transition",
    )
    handed_in = await tendering.tender(owner, TenderStatus.SUBMITTED)
    cancelled = await act(client, tendering, manager, handed_in, "cancel")
    assert cancelled.json()["status"] == "cancelled"
    lost = await tendering.tender(owner, TenderStatus.SUBMITTED)
    assert (await act(client, tendering, manager, lost, "lose")).json()["status"] == "lost"


async def test_deletes_only_an_open_tender_without_documents(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller
) -> None:
    owner = await tendering.person()
    with_documents = await tendering.tender(owner)
    await tendering.link(with_documents, owner)
    handed_in = await tendering.tender(owner, TenderStatus.SUBMITTED)
    for kept in (with_documents, handed_in):
        response = await client.delete(f"{TENDERS}/{kept}", headers=manager.headers)
        assert error_code(response) == (409, "tenders.tender_kept")
        read = await client.get(f"{TENDERS}/{kept}", headers=manager.headers)
        assert read.json()["can_delete"] is False
    mistaken = await tendering.tender(owner)
    deleted = await client.delete(f"{TENDERS}/{mistaken}", headers=manager.headers)
    assert deleted.status_code == 204, deleted.text
    assert await tendering.deadlines(mistaken) == []
