"""A contract's approval and what follows it, over the API, with the real engine (D-089, D-130,
SoD-07, BUSINESS_WORKFLOWS A6 and A7)."""

from datetime import timedelta

import httpx

from app.modules.approvals.tests.support import approval_of, assignees
from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.tests.support import CONTRACTS, Contracting, act, today
from app.modules.sales.tests.support import decide
from app.shared.services.dates import add_months
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_needs_a_way_to_approve_contracts(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person())
    response = await act(client, contracting, manager, contract_id, "submit")
    assert error_code(response) == (409, "contracts.approval_unavailable")
    read = await client.get(f"{CONTRACTS}/{contract_id}", headers=manager.headers)
    assert read.json()["approval"] is None


async def test_goes_for_approval_with_its_dates_and_balanced_milestones(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    await contracting.approved_by(await contracting.person())
    owner = await contracting.person()
    unbalanced = await contracting.contract(owner, milestones=("400.00",))
    response = await act(client, contracting, manager, unbalanced, "submit")
    assert error_code(response) == (409, "contracts.milestones_unbalanced")
    undated = await contracting.contract(owner, starts_on=None)
    response = await act(client, contracting, manager, undated, "submit")
    assert field_errors(response) == {("starts_on", "required")}


async def test_is_approved_through_its_workflow_by_somebody_else(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    approver, owner = await contracting.person(), await contracting.person()
    await contracting.approved_by(approver)
    contract_id = await contracting.contract(owner)
    submitted = await act(client, contracting, manager, contract_id, "submit")
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "in_review"
    instance = await approval_of(contracting.session, contract_id)
    assert await assignees(contracting.session, instance.id) == [approver.user_id]
    # Its page follows the approval, and whoever sent it may withdraw it through it.
    assert submitted.json()["approval"]["workflow_instance_id"] == str(instance.id)
    # The approver reads it while they decide, without any permission of the module.
    reader = contracting.caller(approver)
    seen = await client.get(f"{CONTRACTS}/{contract_id}", headers=reader.headers)
    assert seen.status_code == 200, seen.text
    locked = await client.patch(
        f"{CONTRACTS}/{contract_id}", json={"version": 2, "value": "5"}, headers=manager.headers
    )
    assert error_code(locked) == (409, "contracts.contract_locked")
    decided = await decide(client, contracting.quoting, approver, "approve")
    assert decided.status_code == 200, decided.text
    contract = await contracting.reload(contract_id)
    assert (contract.status, contract.approved_at is not None) == ("approved", True)


async def test_the_owner_does_not_approve_it(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    await contracting.approved_by(owner)
    contract_id = await contracting.contract(owner)
    submitted = await act(client, contracting, manager, contract_id, "submit")
    assert submitted.status_code == 200, submitted.text
    instance = await approval_of(contracting.session, contract_id)
    assert owner.user_id not in await assignees(contracting.session, instance.id)


async def test_comes_back_and_goes_again_or_is_withdrawn(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    approver = await contracting.person()
    await contracting.approved_by(approver)
    contract_id = await contracting.contract(await contracting.person())
    await act(client, contracting, manager, contract_id, "submit")
    returned = await decide(client, contracting.quoting, approver, "return")
    assert returned.status_code == 200, returned.text
    assert (await contracting.reload(contract_id)).status == "returned"
    changed = await client.patch(
        f"{CONTRACTS}/{contract_id}",
        json={"version": (await contracting.reload(contract_id)).version, "warranty_months": 24},
        headers=manager.headers,
    )
    assert changed.status_code == 200, changed.text
    withdrawn = await act(client, contracting, manager, contract_id, "withdraw")
    assert withdrawn.json()["status"] == "draft"


async def test_is_signed_completed_and_its_warranty_runs(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    owner = await contracting.person()
    contract_id = await contracting.contract(owner, ContractStatus.APPROVED, warranty_months=12)
    future = str(today() + timedelta(days=1))
    early = await act(client, contracting, manager, contract_id, "sign", signed_on=future)
    assert field_errors(early) == {("signed_on", "out_of_range")}
    signed = await act(client, contracting, manager, contract_id, "sign")
    assert signed.json()["status"] == "active", signed.text
    assert signed.json()["can_manage_variations"] is True
    completed = await act(client, contracting, manager, contract_id, "complete")
    read = completed.json()
    assert read["status"] == "completed"
    assert read["warranty_ends_on"] == str(add_months(today(), 12))


async def test_is_terminated_with_a_reason(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    ended = await act(client, contracting, manager, contract_id, "terminate", reason="Synthetic")
    assert ended.json()["status"] == "terminated", ended.text
    assert ended.json()["termination_reason"] == "Synthetic"
    again = await act(client, contracting, manager, contract_id, "complete")
    assert error_code(again) == (409, "invalid_state_transition")
