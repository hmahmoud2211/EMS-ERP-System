"""Variation orders over the API (D-130, BUSINESS_WORKFLOWS G): raised on an active contract,
approved internally with their cost estimate, and amending the contract once the customer
accepts."""

import uuid
from datetime import timedelta
from decimal import Decimal

import httpx

from app.modules.contracts.enums import ContractStatus, VariationStatus
from app.modules.contracts.permissions import AMENDMENTS_MANAGE, VARIATIONS_MANAGE, VIEW
from app.modules.contracts.tests.support import (
    CONTRACTS,
    VARIATIONS,
    Contracting,
    act_on_variation,
    today,
)
from app.modules.sales.tests.support import decide
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_is_raised_on_an_active_contract(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    body = {"title": "Synthetic extra sensors", "amount": "150.00", "cost_estimate": "90"}
    draft = await contracting.contract(owner)
    refused = await client.post(
        f"{CONTRACTS}/{draft}/variations", json=body, headers=manager.headers
    )
    assert error_code(refused) == (409, "contracts.contract_inactive")
    active = await contracting.contract(owner, ContractStatus.ACTIVE)
    raised = await client.post(
        f"{CONTRACTS}/{active}/variations", json=body, headers=manager.headers
    )
    assert raised.status_code == 201, raised.text
    read = raised.json()
    assert (read["variation_no"], read["status"], read["cost_estimate"]) == (1, "draft", "90.0000")
    assert read["number"].endswith(" V1")
    contract = await contracting.reload(active)
    assert read["contract_title"] == contract.title
    assert read["currency_code"] == contract.currency_code
    assert (read["approval"], read["can_manage"], read["can_answer"]) == (None, True, True)
    nothing = {"title": "Synthetic", "amount": "0", "extension_days": 0}
    response = await client.post(
        f"{CONTRACTS}/{active}/variations", json=nothing, headers=manager.headers
    )
    assert field_errors(response) == {("amount", "out_of_range")}


async def test_cost_estimates_are_for_those_who_see_figures(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    variation_id = await contracting.variation(contract_id)
    caller = contracting.caller(await contracting.person(), VIEW, VARIATIONS_MANAGE)
    read = (await client.get(f"{VARIATIONS}/{variation_id}", headers=caller.headers)).json()
    assert "cost_estimate" not in read
    body = {"title": "Synthetic", "amount": "10", "cost_estimate": "5"}
    response = await client.post(
        f"{CONTRACTS}/{contract_id}/variations", json=body, headers=caller.headers
    )
    assert error_code(response) == (403, "permission_denied")


async def test_goes_for_approval_with_its_estimate(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    approver = await contracting.person()
    await contracting.approved_by(approver, variations=True)
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    unestimated = await contracting.variation(contract_id, cost_estimate=None)
    response = await act_on_variation(client, contracting, manager, unestimated, "submit")
    assert error_code(response) == (409, "contracts.estimate_missing")
    too_much = await contracting.variation(contract_id, amount=Decimal("-1500"))
    response = await act_on_variation(client, contracting, manager, too_much, "submit")
    assert error_code(response) == (409, "contracts.value_too_low")
    variation_id = await contracting.variation(contract_id)
    submitted = await act_on_variation(client, contracting, manager, variation_id, "submit")
    assert submitted.json()["status"] == "in_review", submitted.text
    assert submitted.json()["approval"]["status"] == "in_review"
    reader = contracting.caller(approver)
    for path in (f"{VARIATIONS}/{variation_id}", f"{CONTRACTS}/{contract_id}"):
        assert (await client.get(path, headers=reader.headers)).status_code == 200
    # The approver decides on it, but neither changes it nor answers for the customer.
    seen = (await client.get(f"{VARIATIONS}/{variation_id}", headers=reader.headers)).json()
    assert (seen["can_manage"], seen["can_answer"]) == (False, False)
    assert "cost_estimate" not in seen
    locked = await client.patch(
        f"{CONTRACTS}/{contract_id}/variations/{variation_id}",
        json={"version": 2, "title": "Synthetic renamed"},
        headers=manager.headers,
    )
    assert error_code(locked) == (409, "contracts.variation_locked")
    decided = await decide(client, contracting.quoting, approver, "approve")
    assert decided.status_code == 200, decided.text
    assert (await contracting.reload_variation(variation_id)).status == "approved"


async def test_accepted_it_amends_the_contract_and_bills_the_addition(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    ends_on = (await contracting.reload(contract_id)).ends_on
    bill_on = today() + timedelta(days=60)
    variation_id = await contracting.variation(
        contract_id, VariationStatus.APPROVED, bill_on=bill_on
    )
    accepted = await act_on_variation(client, contracting, manager, variation_id, "accept")
    assert accepted.json()["status"] == "accepted", accepted.text
    contract = await contracting.reload(contract_id)
    assert contract.value == Decimal("1200.00")
    assert ends_on is not None
    assert contract.ends_on == ends_on + timedelta(days=30)
    added = (await contracting.milestones(contract_id))[-1]
    assert (added.amount, added.due_on, added.variation_id) == (
        Decimal("200.00"),
        bill_on,
        variation_id,
    )
    read = (await client.get(f"{CONTRACTS}/{contract_id}", headers=manager.headers)).json()
    [amendment] = read["amendments"]
    assert (amendment["value_before"], amendment["value_after"]) == ("1000.0000", "1200.0000")
    assert read["milestones_total"]["amount"] == "1200.0000"


async def test_a_reduction_takes_off_the_last_milestones(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    variation_id = await contracting.variation(
        contract_id, VariationStatus.APPROVED, amount=Decimal("-700.00"), extension_days=0
    )
    accepted = await act_on_variation(client, contracting, manager, variation_id, "accept")
    assert accepted.status_code == 200, accepted.text
    assert [each.amount for each in await contracting.milestones(contract_id)] == [
        Decimal("300.00")
    ]
    assert (await contracting.reload(contract_id)).value == Decimal("300.00")


async def test_the_answer_is_for_whoever_records_amendments(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    variation_id = await contracting.variation(contract_id, VariationStatus.APPROVED)
    raiser = contracting.caller(await contracting.person(), VIEW, VARIATIONS_MANAGE)
    refused = await act_on_variation(client, contracting, raiser, variation_id, "accept")
    assert error_code(refused) == (403, "permission_denied")
    answerer = contracting.caller(await contracting.person(), VIEW, AMENDMENTS_MANAGE)
    declined = await act_on_variation(client, contracting, answerer, variation_id, "decline")
    assert declined.json()["status"] == "declined", declined.text
    assert (await contracting.reload(contract_id)).value == Decimal("1000.00")


async def test_lists_and_deletes_drafts(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    draft = await contracting.variation(contract_id)
    approved = await contracting.variation(contract_id, VariationStatus.APPROVED)
    listed = await client.get(f"{CONTRACTS}/{contract_id}/variations", headers=manager.headers)
    assert [uuid.UUID(each["id"]) for each in listed.json()] == [draft, approved]
    path = f"{CONTRACTS}/{contract_id}/variations"
    assert (await client.delete(f"{path}/{draft}", headers=manager.headers)).status_code == 204
    kept = await client.delete(f"{path}/{approved}", headers=manager.headers)
    assert error_code(kept) == (409, "contracts.variation_locked")
