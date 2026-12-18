"""The bill of quantities over the API: sections, lines, their order, and their costs (D-126)."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx
import pytest

from app.modules.sales.models import QuotationLine, QuotationSection
from app.modules.sales.permissions import UPDATE, VIEW
from app.modules.sales.services import boq
from app.modules.sales.tests.support import QUOTATIONS, Quoting
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

SENSOR = {
    "kind": "equipment",
    "description": "Synthetic sensor",
    "unit": "pcs",
    "quantity": "3",
    "unit_price": "0.335",
    "unit_cost": "0.2",
}


@dataclass(frozen=True)
class Seen:
    """A section or a line as it was read: the API shares the test's session, and expires it."""

    id: uuid.UUID
    version: int
    position: int
    name: str
    section_id: uuid.UUID | None = None


async def bill(quoting: Quoting, quotation_id: uuid.UUID) -> tuple[list[Seen], list[Seen]]:
    """The current revision's, in order."""
    revision = await quoting.current(quotation_id)
    sections = await quoting.office.all(
        QuotationSection, QuotationSection.revision_id == revision.id
    )
    lines = await quoting.office.all(QuotationLine, QuotationLine.revision_id == revision.id)
    return sorted(
        (Seen(each.id, each.version, each.position, each.title) for each in sections),
        key=lambda each: each.position,
    ), sorted(
        (
            Seen(each.id, each.version, each.position, each.description, each.section_id)
            for each in lines
        ),
        key=lambda each: (str(each.section_id), each.position),
    )


async def add(
    client: httpx.AsyncClient, caller: Caller, quotation_id: uuid.UUID, what: str, **body: Any
) -> httpx.Response:
    return await client.post(
        f"{QUOTATIONS}/{quotation_id}/{what}", json=body, headers=caller.headers
    )


async def test_each_line_is_rounded_to_the_currency_and_counted(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    [section], _ = await bill(quoting, quotation_id)
    response = await add(
        client, manager, quotation_id, "lines", section_id=str(section.id), **SENSOR
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["total"] == {"amount": "1001.0100", "currency": "EGP"}
    [read] = body["revision"]["sections"]
    assert read["subtotal"] == "1001.0100"
    sensor = read["lines"][1]
    assert (sensor["position"], sensor["amount"], sensor["cost_amount"]) == (2, "1.0100", "0.6000")
    assert (body["revision"]["cost_total"], body["revision"]["uncosted_lines"]) == ("600.6000", 0)


async def test_sections_and_lines_keep_the_order_they_are_given(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    [original], _ = await bill(quoting, quotation_id)
    await add(client, manager, quotation_id, "sections", title="Synthetic last")
    await add(client, manager, quotation_id, "sections", title="Synthetic first", position=1)
    sections, _ = await bill(quoting, quotation_id)
    assert [each.name for each in sections] == [
        "Synthetic first",
        "Synthetic section",
        "Synthetic last",
    ]
    response = await add(
        client, manager, quotation_id, "lines", section_id=str(original.id), position=1, **SENSOR
    )
    assert response.status_code == 201, response.text
    _, lines = await bill(quoting, quotation_id)
    assert [(each.name, each.position) for each in lines] == [
        ("Synthetic sensor", 1),
        ("Synthetic controller", 2),
    ]
    controller = lines[1]
    # Moved to the end of another section: the one it left is numbered again.
    last = sections[2]
    response = await client.patch(
        f"{QUOTATIONS}/{quotation_id}/lines/{controller.id}",
        json={"version": controller.version, "section_id": str(last.id)},
        headers=manager.headers,
    )
    assert response.status_code == 200, response.text
    _, lines = await bill(quoting, quotation_id)
    assert {(each.name, each.section_id, each.position) for each in lines} == {
        ("Synthetic sensor", original.id, 1),
        ("Synthetic controller", last.id, 1),
    }
    response = await client.delete(
        f"{QUOTATIONS}/{quotation_id}/sections/{original.id}", headers=manager.headers
    )
    assert response.status_code == 200, response.text
    sections, lines = await bill(quoting, quotation_id)
    assert [(each.name, each.position) for each in sections] == [
        ("Synthetic first", 1),
        ("Synthetic last", 2),
    ]
    assert [each.name for each in lines] == ["Synthetic controller"]
    assert response.json()["total"]["amount"] == "1000.0000"


async def test_a_section_or_line_changes_at_the_version_it_was_read(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    [section], [line] = await bill(quoting, quotation_id)
    url = f"{QUOTATIONS}/{quotation_id}"
    changed = await client.patch(
        f"{url}/sections/{section.id}",
        json={"version": section.version, "title": "Synthetic renamed"},
        headers=manager.headers,
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["revision"]["sections"][0]["title"] == "Synthetic renamed"
    stale = await client.patch(
        f"{url}/sections/{section.id}",
        json={"version": section.version, "title": "Synthetic again"},
        headers=manager.headers,
    )
    assert error_code(stale) == (409, "version_conflict")
    body = {"version": line.version, "quantity": "4"}
    changed = await client.patch(f"{url}/lines/{line.id}", json=body, headers=manager.headers)
    assert changed.json()["total"]["amount"] == "2000.0000"
    stale = await client.patch(f"{url}/lines/{line.id}", json=body, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")


async def test_a_line_belongs_to_a_section_of_the_same_revision(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    quotation_id, other_id = await quoting.quotation(owner), await quoting.quotation(owner)
    [theirs], [their_line] = await bill(quoting, other_id)
    response = await add(
        client, manager, quotation_id, "lines", section_id=str(theirs.id), **SENSOR
    )
    assert field_errors(response) == {("section_id", "invalid_reference")}
    for url in (f"lines/{their_line.id}", f"sections/{theirs.id}"):
        response = await client.delete(
            f"{QUOTATIONS}/{quotation_id}/{url}", headers=manager.headers
        )
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("status", ["in_review", "approved", "rejected", "sent"])
async def test_the_bill_changes_only_while_the_revision_is_a_draft_or_returned(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, status: str
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), status)
    _, [line] = await bill(quoting, quotation_id)
    response = await add(client, manager, quotation_id, "sections", title="Synthetic")
    assert error_code(response) == (409, "sales.revision_locked")
    response = await client.delete(
        f"{QUOTATIONS}/{quotation_id}/lines/{line.id}", headers=manager.headers
    )
    assert error_code(response) == (409, "sales.revision_locked")
    assert len((await bill(quoting, quotation_id))[1]) == 1


async def test_the_bill_has_room_for_so_many(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(boq, "MAX_SECTIONS", 1)
    monkeypatch.setattr(boq, "MAX_LINES", 1)
    quotation_id = await quoting.quotation(await quoting.person())
    [section], _ = await bill(quoting, quotation_id)
    response = await add(client, manager, quotation_id, "sections", title="Synthetic")
    assert error_code(response) == (409, "sales.boq_full")
    response = await add(
        client, manager, quotation_id, "lines", section_id=str(section.id), **SENSOR
    )
    assert error_code(response) == (409, "sales.boq_full")


async def test_costs_come_and_go_with_cost_view(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    [section], [line] = await bill(quoting, quotation_id)
    caller = quoting.caller(await quoting.person(), VIEW, UPDATE)
    url = f"{QUOTATIONS}/{quotation_id}"
    response = await client.get(url, headers=caller.headers)
    assert response.status_code == 200, response.text
    body = response.json()
    revision = body["revision"]
    assert body["can_see_costs"] is False
    assert not {"cost_total", "margin", "margin_percent", "uncosted_lines"} & revision.keys()
    [read] = revision["sections"][0]["lines"]
    assert not {"unit_cost", "cost_amount"} & read.keys()
    assert read["unit_price"] == "500.0000"
    numbered = await client.get(f"{url}/revisions/1", headers=caller.headers)
    assert "cost_total" not in numbered.json()
    assert "unit_cost" not in numbered.json()["sections"][0]["lines"][0]
    # Whoever doesn't see costs doesn't write them either.
    refused = await add(client, caller, quotation_id, "lines", section_id=str(section.id), **SENSOR)
    assert error_code(refused) == (403, "permission_denied")
    body = {"version": line.version, "unit_cost": "1"}
    refused = await client.patch(f"{url}/lines/{line.id}", json=body, headers=caller.headers)
    assert error_code(refused) == (403, "permission_denied")
    priced = {name: value for name, value in SENSOR.items() if name != "unit_cost"}
    added = await add(client, caller, quotation_id, "lines", section_id=str(section.id), **priced)
    assert added.status_code == 201, added.text
    assert "unit_cost" not in added.json()["revision"]["sections"][0]["lines"][1]
    added_lines = await quoting.office.all(QuotationLine, QuotationLine.id != line.id)
    assert [each.cost_amount for each in added_lines] == [None]
