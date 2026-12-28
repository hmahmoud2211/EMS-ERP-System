"""Projects without a contract, such as internal work (D-138)."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.projects.permissions import CREATE, VIEW
from app.modules.projects.tests.support import PROJECTS, Delivery
from tests.support.access import Caller
from tests.support.api import field_errors


async def _body(delivery: Delivery, **values: Any) -> dict[str, Any]:
    body = await delivery.body(uuid.uuid7(), **values)
    del body["contract_id"]
    return body


async def _customer(delivery: Delivery) -> uuid.UUID:
    contract = await delivery.contracting.reload(await delivery.signed(await delivery.person()))
    return contract.customer_id


async def test_internal_work_has_no_contract_nor_customer(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    # Several of them: only a contract is limited to one project.
    for name in ("Synthetic research", "Synthetic training"):
        body = await _body(delivery, name=name)
        response = await client.post(PROJECTS, json=body, headers=manager.headers)
        assert response.status_code == 201, response.text
        read = response.json()
        nothing = ("contract", "customer", "contract_value", "starts_on", "due_on")
        assert [read[field] for field in nothing] == [None] * 5
        assert (await delivery.account(uuid.UUID(read["id"])))[1:] == (name, True)
    listed = await client.get(PROJECTS, headers=manager.headers)
    assert [each["customer"] for each in listed.json()["items"]] == [None, None]
    changed = await client.patch(
        f"{PROJECTS}/{read['id']}",
        json={"version": read["version"], "location": "Synthetic site"},
        headers=manager.headers,
    )
    assert changed.status_code == 200, changed.text


async def test_it_may_name_a_customer(
    client: httpx.AsyncClient, delivery: Delivery, elsewhere: Delivery, manager: Caller
) -> None:
    customer_id = str(await _customer(delivery))
    body = await _body(delivery, name="Synthetic pilot", customer_id=customer_id)
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    assert response.json()["customer"]["id"] == customer_id
    blind = delivery.caller(await delivery.person(), VIEW, CREATE)
    foreign = body | {"customer_id": str(await _customer(elsewhere))}
    for refused, caller in ((body, blind), (foreign, manager)):
        response = await client.post(PROJECTS, json=refused, headers=caller.headers)
        assert field_errors(response) == {("customer_id", "invalid_reference")}


async def test_it_needs_a_name(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    response = await client.post(PROJECTS, json=await _body(delivery), headers=manager.headers)
    assert field_errors(response) == {("name", "required")}


async def test_a_contract_says_whose_it_is(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    body = await delivery.body(
        await delivery.signed(await delivery.person()), customer_id=str(await _customer(delivery))
    )
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert field_errors(response) == {("customer_id", "invalid_reference")}


async def test_the_database_keeps_a_contract_with_its_customer(delivery: Delivery) -> None:
    owner = await delivery.person()
    contract_id = await delivery.signed(owner)
    with pytest.raises(IntegrityError, match="contract_has_customer"):
        await delivery.project(owner, contract_id=contract_id, customer_id=None)


async def test_its_milestones_stand_for_no_payment(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), contract_id=None)
    url = f"{PROJECTS}/{project_id}/milestones"
    body = {"name": "Synthetic prototype", "due_on": "2030-01-31"}
    added = await client.post(url, json=body, headers=manager.headers)
    assert added.status_code == 201, added.text
    assert added.json()["contract_payments"] == []
    paid = body | {"contract_milestone_id": str(uuid.uuid7())}
    refused = await client.post(url, json=paid, headers=manager.headers)
    assert field_errors(refused) == {("contract_milestone_id", "invalid_reference")}
