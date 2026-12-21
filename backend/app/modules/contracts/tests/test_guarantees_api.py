"""A contract's bank guarantees over the API (D-130): kept while they matter, and given back."""

from datetime import timedelta

import httpx

from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.tests.support import CONTRACTS, Contracting, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_is_added_in_the_contracts_currency_by_default(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    body = {
        "kind": "performance",
        "issuer": "Synthetic Bank",
        "amount": "100.00",
        "expires_on": str(today() + timedelta(days=90)),
        "remind_days_before": 30,
    }
    added = await client.post(
        f"{CONTRACTS}/{contract_id}/guarantees", json=body, headers=manager.headers
    )
    assert added.status_code == 201, added.text
    [guarantee] = added.json()["guarantees"]
    assert guarantee["amount"] == {"amount": "100.0000", "currency": "EGP"}
    assert (guarantee["status"], guarantee["expired"]) == ("active", False)
    no_expiry = body | {"expires_on": None}
    refused = await client.post(
        f"{CONTRACTS}/{contract_id}/guarantees", json=no_expiry, headers=manager.headers
    )
    assert field_errors(refused) == {("expires_on", "required")}


async def test_once_given_back_it_changes_no_more(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.COMPLETED)
    guarantee_id = await contracting.guarantee(contract_id, issued_on=today())
    path = f"{CONTRACTS}/{contract_id}/guarantees/{guarantee_id}"
    released = await client.post(
        f"{path}/actions/release", json={"version": 1}, headers=manager.headers
    )
    assert released.status_code == 200, released.text
    assert released.json()["guarantees"][0]["status"] == "released"
    changed = await client.patch(
        path, json={"version": 2, "issuer": "Synthetic"}, headers=manager.headers
    )
    assert error_code(changed) == (409, "contracts.guarantee_released")


async def test_shows_an_active_one_whose_day_passed_as_expired(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.ACTIVE)
    await contracting.guarantee(contract_id, expires_on=today() - timedelta(days=1))
    read = (await client.get(f"{CONTRACTS}/{contract_id}", headers=manager.headers)).json()
    assert read["guarantees"][0]["expired"] is True


async def test_is_not_added_to_a_terminated_contract(
    client: httpx.AsyncClient, contracting: Contracting, manager: Caller
) -> None:
    contract_id = await contracting.contract(await contracting.person(), ContractStatus.TERMINATED)
    body = {"kind": "warranty", "issuer": "Synthetic Bank", "amount": "10"}
    refused = await client.post(
        f"{CONTRACTS}/{contract_id}/guarantees", json=body, headers=manager.headers
    )
    assert error_code(refused) == (409, "contracts.contract_locked")
