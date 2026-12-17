"""Setting up the pipeline (D-034, D-122)."""

from typing import Any

import httpx
import pytest

from app.modules.crm.services import stages as stage_service
from app.modules.crm.tests.support import OPPORTUNITIES, STAGES, SalesOffice
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def names(client: httpx.AsyncClient, caller: Caller) -> list[str]:
    response = await client.get(STAGES, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [stage["name_en"] for stage in response.json()["items"]]


async def patched(
    client: httpx.AsyncClient, caller: Caller, stage_id: object, **values: Any
) -> httpx.Response:
    url = f"{STAGES}/{stage_id}"
    return await client.patch(url, json={"version": 1} | values, headers=caller.headers)


async def test_starts_with_the_default_pipeline(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    await office.stages()
    response = await client.get(STAGES, headers=reader.headers)
    stages = [(s["name_en"], s["outcome"], s["probability"]) for s in response.json()["items"]]
    assert stages == [
        ("New lead", "open", "10.00"),
        ("Contacted", "open", "20.00"),
        ("Qualified", "open", "40.00"),
        ("Technical evaluation", "open", "50.00"),
        ("Quotation", "open", "60.00"),
        ("Negotiation", "open", "80.00"),
        ("Won", "won", "100.00"),
        ("Lost", "lost", "0.00"),
    ]


async def test_a_new_stage_goes_after_those_of_its_outcome(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    await office.stages()
    added = [
        {"name_en": "Site survey", "probability": "45"},
        {"name_en": "Won by tender", "outcome": "won"},
        {"name_en": "Postponed", "outcome": "lost", "probability": "0"},
    ]
    for body in added:
        response = await client.post(STAGES, json=body, headers=manager.headers)
        assert response.status_code == 201, response.text
    order = await names(client, manager)
    assert order[5:] == [
        *("Negotiation", "Site survey", "Won", "Won by tender"),
        *("Lost", "Postponed"),
    ]


async def test_how_probable_a_stage_is_follows_its_outcome(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    cases: list[tuple[dict[str, str], str]] = [
        ({"name_en": "X"}, "required"),
        ({"name_en": "X", "probability": "100.5"}, "out_of_range"),
        ({"name_en": "X", "outcome": "won", "probability": "90"}, "out_of_range"),
    ]
    for body, code in cases:
        response = await client.post(STAGES, json=body, headers=manager.headers)
        assert field_errors(response) == {("probability", code)}
    refused = await patched(client, manager, stages["Won"], probability="99")
    assert field_errors(refused) == {("probability", "out_of_range")}
    changed = await patched(client, manager, stages["Quotation"], probability="65", name_en="Offer")
    assert (changed.json()["probability"], changed.json()["name_en"]) == ("65.00", "Offer")
    unknown = await patched(client, manager, stages["Quotation"], version=2, outcome="won")
    assert field_errors(unknown) == {("outcome", "unknown_field")}


async def test_puts_the_stages_in_another_order(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    order = [str(stage_id) for stage_id in reversed(stages.values())]
    url = f"{STAGES}/actions/reorder"
    response = await client.post(url, json={"stage_ids": order}, headers=manager.headers)
    assert [stage["id"] for stage in response.json()["items"]] == order
    assert await names(client, manager) == list(reversed(stages))
    for wrong in (order[:-1], [*order[:-1], order[0]]):
        refused = await client.post(url, json={"stage_ids": wrong}, headers=manager.headers)
        assert field_errors(refused) == {("stage_ids", "invalid_reference")}


async def test_a_stage_with_open_opportunities_stays_in_use(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    await office.opportunity(await office.person(), "Quotation")
    occupied = await patched(client, manager, stages["Quotation"], active=False)
    assert error_code(occupied) == (409, "crm.stage_occupied")
    idle = await patched(client, manager, stages["Contacted"], active=False)
    assert idle.json()["active"] is False
    customer_id = await office.customer(await office.person())
    body = {
        "title": "Synthetic",
        "customer_id": str(customer_id),
        "stage_id": str(stages["Contacted"]),
    }
    refused = await client.post(OPPORTUNITIES, json=body, headers=manager.headers)
    assert field_errors(refused) == {("stage_id", "inactive_reference")}
    summary = await client.get(f"{OPPORTUNITIES}/summary", headers=manager.headers)
    shown = [each["stage"]["name_en"] for each in summary.json()["stages"]]
    assert "Contacted" not in shown


async def test_one_stage_of_each_outcome_stays_in_use(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    await office.opportunity(await office.person(), "Won")
    for name in ("Won", "Lost"):
        last = await patched(client, manager, stages[name], active=False)
        assert error_code(last) == (409, "crm.stage_required")
    another = {"name_en": "Won by tender", "outcome": "won"}
    await client.post(STAGES, json=another, headers=manager.headers)
    # What is won is over, so it keeps no stage in use.
    version = {each["id"]: each["version"] for each in await _stages(client, manager)}
    retired = await patched(
        client, manager, stages["Won"], version=version[str(stages["Won"])], active=False
    )
    assert retired.json()["active"] is False
    summary = await client.get(f"{OPPORTUNITIES}/summary", headers=manager.headers)
    assert {"Won", "Won by tender"} <= {
        each["stage"]["name_en"] for each in summary.json()["stages"]
    }


async def _stages(client: httpx.AsyncClient, caller: Caller) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = (await client.get(STAGES, headers=caller.headers)).json()["items"]
    return items


async def test_a_pipeline_has_so_many_stages(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(stage_service, "MAX_STAGES", len(await office.stages()))
    body = {"name_en": "One too many", "probability": "5"}
    response = await client.post(STAGES, json=body, headers=manager.headers)
    assert error_code(response) == (409, "crm.list_full")
    taken = await patched(client, manager, (await office.stages())["Won"], name_en="Lost")
    assert error_code(taken) == (409, "duplicate_record")
