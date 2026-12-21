"""Contracts over the API (D-130, BUSINESS_WORKFLOWS A6): converted once from what was agreed,
changed until they go for approval, and deleted only if never approved."""

import uuid
from datetime import timedelta
from decimal import Decimal

import httpx

from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.permissions import CREATE, UPDATE, VIEW
from app.modules.contracts.tests.support import CONTRACTS, Contracting, today
from app.modules.tenders.enums import TenderStatus
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_converts_an_accepted_quotation_with_what_it_agreed(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    quotation_id = await contracting.quoting.quotation(owner, "accepted")
    body = {"quotation_id": str(quotation_id), "advance_percent": "10", "warranty_months": 12}
    response = await client.post(CONTRACTS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    read = response.json()
    assert read["number"].startswith("CON-")
    assert read["status"] == "draft"
    assert read["owner"]["id"] == str(owner.user_id)
    assert read["source"] == {
        "quotation_id": str(quotation_id),
        "revision_no": 1,
        "tender_id": None,
    }
    assert (read["value"]["amount"], read["value"]["currency"]) == ("1000.0000", "EGP")
    assert read["advance"]["amount"] == "100.00"
    assert (read["expected_cost"], read["margin"], read["margin_percent"]) == (
        "600.0000",
        "400.0000",
        "40.00",
    )
    assert read["milestones"] == []


async def test_converts_an_awarded_tender_for_the_value_it_won(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    customer_id = await contracting.office.customer(owner)
    quotation_id = await contracting.quoting.quotation(owner, "accepted", customer_id=customer_id)
    tender_id = await contracting.tendering.tender(
        owner,
        TenderStatus.AWARDED,
        customer_id=customer_id,
        quotation_id=quotation_id,
        submitted_revision_no=1,
    )
    response = await client.post(
        CONTRACTS, json={"tender_id": str(tender_id)}, headers=manager.headers
    )
    assert response.status_code == 201, response.text
    read = response.json()
    assert read["value"]["amount"] == "900.0000"
    assert read["source"]["tender_id"] == str(tender_id)
    assert read["source"]["quotation_id"] == str(quotation_id)
    again = await client.post(
        CONTRACTS, json={"quotation_id": str(quotation_id)}, headers=manager.headers
    )
    # Its commercial offer became the contract too.
    assert error_code(again) == (409, "contracts.already_converted")


async def test_each_source_becomes_one_contract(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    quotation_id = await contracting.quoting.quotation(await contracting.person(), "accepted")
    body = {"quotation_id": str(quotation_id)}
    first = await client.post(CONTRACTS, json=body, headers=manager.headers)
    assert first.status_code == 201, first.text
    second = await client.post(CONTRACTS, json=body, headers=manager.headers)
    assert error_code(second) == (409, "contracts.already_converted")


async def test_converts_only_what_was_agreed(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    sent = await contracting.quoting.quotation(owner, "sent")
    open_tender = await contracting.tendering.tender(owner)
    for field, record_id in (("quotation_id", sent), ("tender_id", open_tender)):
        response = await client.post(
            CONTRACTS, json={field: str(record_id)}, headers=manager.headers
        )
        assert field_errors(response) == {(field, "invalid_reference")}
    both = {"quotation_id": str(sent), "tender_id": str(open_tender)}
    response = await client.post(CONTRACTS, json=both, headers=manager.headers)
    assert field_errors(response) == {("tender_id", "invalid_choice")}


async def test_converts_only_quotations_the_caller_sees(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    quotation_id = await contracting.quoting.quotation(await contracting.person(), "accepted")
    caller = contracting.caller(await contracting.person(), VIEW, CREATE)
    response = await client.post(
        CONTRACTS, json={"quotation_id": str(quotation_id)}, headers=caller.headers
    )
    assert field_errors(response) == {("quotation_id", "invalid_reference")}


async def test_changes_its_terms_until_it_goes_for_approval(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    draft = await contracting.contract(owner)
    body = {"version": 1, "retention_percent": "5", "ends_on": str(today() + timedelta(days=90))}
    changed = await client.patch(f"{CONTRACTS}/{draft}", json=body, headers=manager.headers)
    assert changed.status_code == 200, changed.text
    assert changed.json()["retention"]["amount"] == "50.00"
    backwards = {"version": 2, "ends_on": str(today() - timedelta(days=1))}
    refused = await client.patch(f"{CONTRACTS}/{draft}", json=backwards, headers=manager.headers)
    assert field_errors(refused) == {("ends_on", "out_of_range")}
    approved = await contracting.contract(owner, ContractStatus.APPROVED)
    locked = await client.patch(
        f"{CONTRACTS}/{approved}", json={"version": 1, "value": "5"}, headers=manager.headers
    )
    assert error_code(locked) == (409, "contracts.contract_locked")
    other = await contracting.person()
    handed = await client.patch(
        f"{CONTRACTS}/{approved}",
        json={"version": 1, "owner_user_id": str(other.user_id)},
        headers=manager.headers,
    )
    assert handed.status_code == 200, handed.text
    assert (await contracting.reload(approved)).owner_user_id == other.user_id


async def test_milestones_change_while_its_terms_do(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), milestones=())
    added = await client.post(
        f"{CONTRACTS}/{contract_id}/milestones",
        json={"title": "Synthetic delivery", "amount": "250.00", "due_on": str(today())},
        headers=manager.headers,
    )
    assert added.status_code == 201, added.text
    [milestone] = added.json()["milestones"]
    assert (milestone["position"], milestone["percent"]) == (1, "25.00")
    assert added.json()["milestones_total"]["amount"] == "250.0000"
    path = f"{CONTRACTS}/{contract_id}/milestones/{milestone['id']}"
    changed = await client.patch(
        path, json={"version": 1, "amount": "1000"}, headers=manager.headers
    )
    assert changed.json()["milestones"][0]["percent"] == "100.00"
    removed = await client.delete(path, headers=manager.headers)
    assert removed.json()["milestones"] == []


async def test_deletes_only_one_never_approved(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    draft = await contracting.contract(owner)
    approved = await contracting.contract(owner, ContractStatus.APPROVED)
    deleted = await client.delete(f"{CONTRACTS}/{draft}", headers=manager.headers)
    assert deleted.status_code == 204
    kept = await client.delete(f"{CONTRACTS}/{approved}", headers=manager.headers)
    assert error_code(kept) == (409, "contracts.contract_kept")


async def test_figures_show_only_to_those_who_may_see_them(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    contract_id = await contracting.contract(await contracting.person())
    caller = contracting.caller(await contracting.person(), VIEW, UPDATE)
    read = (await client.get(f"{CONTRACTS}/{contract_id}", headers=caller.headers)).json()
    assert {"expected_cost", "margin", "margin_percent"}.isdisjoint(read)
    assert read["can_see_financials"] is False
    assert read["value"]["amount"] == "1000.0000"


async def test_lists_the_newest_first(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    older = await contracting.contract(owner)
    newer = await contracting.contract(owner, value=Decimal("1000.00"))
    listed = await client.get(CONTRACTS, headers=manager.headers)
    assert [uuid.UUID(each["id"]) for each in listed.json()["items"]][:2] == [newer, older]
