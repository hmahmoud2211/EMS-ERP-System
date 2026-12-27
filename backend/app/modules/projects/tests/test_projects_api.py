"""Projects over the API (D-135, BUSINESS_WORKFLOWS A8): started once from a signed contract,
changed until they are over, and deleted only in planning."""

import uuid
from datetime import timedelta

import httpx
import pytest

from app.modules.projects.enums import ProjectStatus
from app.modules.projects.models import PROJECT
from app.modules.projects.tests.support import PROJECTS, Delivery, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_starts_from_a_signed_contract_with_what_it_says(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    contract_id = await delivery.signed(await delivery.person())
    contract = await delivery.contracting.reload(contract_id)
    customer_id = contract.customer_id
    body = await delivery.body(contract_id)
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    read = response.json()
    assert response.headers["Location"].endswith(f"{PROJECTS}/{read['id']}")
    assert read["number"].startswith(f"PRJ-{today().year}-")
    assert (read["name"], read["status"], read["priority"], read["completion_percent"]) == (
        "Synthetic BMS contract",
        "planning",
        "normal",
        0,
    )
    assert read["contract"]["id"] == str(contract_id)
    assert read["customer"]["id"] == str(customer_id)
    assert read["manager"]["id"] == str(manager.user_id)
    # The department is limited to the branch.
    assert read["branch"]["id"] == str(delivery.branch_id)
    assert (read["starts_on"], read["due_on"]) == (
        today().isoformat(),
        (today() + timedelta(days=365)).isoformat(),
    )
    assert read["contract_value"] == {"amount": "1000.0000", "currency": "EGP"}
    assert (read["member_count"], read["overdue"]) == (0, False)
    account = await delivery.account(uuid.UUID(read["id"]))
    assert account == (read["number"], "Synthetic BMS contract", True)


async def test_a_contract_has_one_project(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    body = await delivery.body(await delivery.signed(await delivery.person()))
    first = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert first.status_code == 201, first.text
    second = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert error_code(second) == (409, "projects.contract_has_project")


@pytest.mark.parametrize(
    "status",
    ["draft", "in_review", "returned", "rejected", "approved", "completed", "terminated"],
)
async def test_refuses_a_contract_that_is_not_signed_and_running(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, status: str
) -> None:
    contract_id = await delivery.contracting.contract(await delivery.person(), status)
    body = await delivery.body(contract_id)
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert field_errors(response) == {("contract_id", "invalid_reference")}


async def test_refuses_a_contract_the_caller_does_not_see(
    client: httpx.AsyncClient, delivery: Delivery, elsewhere: Delivery, manager: Caller
) -> None:
    person = await delivery.person()
    contract_id = await delivery.signed(await delivery.person())
    blind = delivery.caller(person, "projects.view", "projects.create")
    refused = await client.post(
        PROJECTS, json=await delivery.body(contract_id), headers=blind.headers
    )
    assert field_errors(refused) == {("contract_id", "invalid_reference")}
    foreign = await delivery.body(await elsewhere.signed(await elsewhere.person()))
    response = await client.post(PROJECTS, json=foreign, headers=manager.headers)
    assert field_errors(response) == {("contract_id", "invalid_reference")}


async def test_refuses_references_that_are_not_in_use_here(
    client: httpx.AsyncClient, delivery: Delivery, elsewhere: Delivery, manager: Caller
) -> None:
    body = await delivery.body(await delivery.signed(await delivery.person()))
    for changed in (
        {"category_id": str(await elsewhere.category())},
        {"department_id": str(elsewhere.department_id)},
        {"branch_id": str(elsewhere.branch_id)},
        {"manager_user_id": str(uuid.uuid7())},
    ):
        response = await client.post(PROJECTS, json=body | changed, headers=manager.headers)
        [field] = changed
        assert field_errors(response) == {(field, "invalid_reference")}


async def test_refuses_a_type_that_is_out_of_use(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    body = await delivery.body(
        await delivery.signed(await delivery.person()),
        category_id=str(await delivery.category(status="inactive")),
    )
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert field_errors(response) == {("category_id", "inactive_reference")}


async def test_the_plan_ends_after_it_starts(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    body = await delivery.body(
        await delivery.signed(await delivery.person()), starts_on="2030-02-01", due_on="2030-01-31"
    )
    response = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert field_errors(response) == {("due_on", "out_of_range")}


async def test_changes_with_its_account_until_it_is_over(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    project_id = await delivery.project(owner, ProjectStatus.ACTIVE)
    url = f"{PROJECTS}/{project_id}"
    changed = await client.patch(
        url,
        json={"version": 1, "name": "Synthetic new name", "completion_percent": 40},
        headers=manager.headers,
    )
    assert changed.status_code == 200, changed.text
    assert (changed.json()["name"], changed.json()["completion_percent"]) == (
        "Synthetic new name",
        40,
    )
    assert (await delivery.account(project_id))[1] == "Synthetic new name"
    stale = await client.patch(url, json={"version": 1, "name": "Late"}, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")
    whole = await client.patch(
        url, json={"version": 2, "completion_percent": 100}, headers=manager.headers
    )
    assert field_errors(whole) == {("completion_percent", "out_of_range")}
    for status in (ProjectStatus.CLOSED, ProjectStatus.CANCELLED):
        over = await delivery.project(owner, status)
        response = await client.patch(
            f"{PROJECTS}/{over}", json={"version": 1, "name": "Late"}, headers=manager.headers
        )
        assert error_code(response) == (409, "projects.project_over")


async def test_a_retired_type_stays_on_the_projects_of_it(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    category_id = await delivery.category(status="inactive")
    project_id = await delivery.project(await delivery.person(), category_id=category_id)
    response = await client.patch(
        f"{PROJECTS}/{project_id}",
        json={"version": 1, "category_id": str(category_id), "location": "Synthetic site"},
        headers=manager.headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["location"] == "Synthetic site"


async def test_deletes_only_one_in_planning_without_documents(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    planned, documented = await delivery.project(owner), await delivery.project(owner)
    active = await delivery.project(owner, ProjectStatus.ACTIVE)
    await delivery.member(planned, owner)
    library = delivery.contracting.library
    caller = delivery.caller(owner, "documents.view", "projects.view", "projects.update")
    linked = await client.post(
        "/api/v1/document-links",
        json={
            "document_id": str(await library.document(owner)),
            "record_type": PROJECT,
            "record_id": str(documented),
        },
        headers=caller.headers,
    )
    assert linked.status_code == 201, linked.text
    for project_id in (documented, active):
        kept = await client.delete(f"{PROJECTS}/{project_id}", headers=manager.headers)
        assert error_code(kept) == (409, "projects.project_kept")
    contract_id = (await delivery.reload(planned)).contract_id
    gone = await client.delete(f"{PROJECTS}/{planned}", headers=manager.headers)
    assert gone.status_code == 204, gone.text
    assert not (await delivery.account(planned))[2]
    again = await client.post(
        PROJECTS, json=await delivery.body(contract_id), headers=manager.headers
    )
    assert again.status_code == 201, again.text


async def test_lists_filters_and_finds(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    late = await delivery.project(
        owner,
        ProjectStatus.ACTIVE,
        name="Synthetic pumping station",
        due_on=today() - timedelta(days=1),
    )
    await delivery.project(owner, priority="urgent")
    for query, expected in (
        ({"status": "active"}, [str(late)]),
        ({"q": "pumping"}, [str(late)]),
    ):
        response = await client.get(PROJECTS, params=query, headers=manager.headers)
        assert response.status_code == 200, response.text
        assert [item["id"] for item in response.json()["items"]] == expected
        assert response.json()["items"][0]["overdue"] is True
    everything = await client.get(PROJECTS, headers=manager.headers)
    assert len(everything.json()["items"]) == 2
    found = await client.get(
        "/api/v1/search", params={"q": "pumping station"}, headers=manager.headers
    )
    assert found.status_code == 200, found.text
    assert f"/projects/{late}" in found.text
