"""Products, over the API (D-161)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.inventory.models import PRODUCT
from app.modules.inventory.tests.support import BY_BARCODE, PRODUCTS, Stockroom, listed
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions


async def add(client: httpx.AsyncClient, caller: Caller, body: dict[str, Any]) -> httpx.Response:
    return await client.post(PRODUCTS, json=body, headers=caller.headers)


async def change(
    client: httpx.AsyncClient, caller: Caller, product_id: object, **changes: Any
) -> httpx.Response:
    body = {"version": 1} | changes
    return await client.patch(f"{PRODUCTS}/{product_id}", json=body, headers=caller.headers)


async def test_adds_a_product_with_everything_about_it(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    body = await stockroom.body(
        name_ar="مقياس تدفق تجريبي",
        manufacturer_id=str(await stockroom.manufacturer(name_en="Synthetic maker")),
        brand="Synthetic brand",
        model_number="SF-100",
        part_number="7ME-6520",
        barcode="https://example.test/p?a=1,2",
        tracking="serial",
        description="Synthetic",
        specifications=[
            {"label_en": "Range", "number_value": "12.50", "number_unit": "bar"},
            {"label_ar": "الخامة", "text_value": "Steel"},
            {"label_en": "Display", "yes_no_value": False},
        ],
    )
    response = await add(client, manager, body)
    assert response.status_code == 201, response.text
    product = response.json()
    assert response.headers["Location"].endswith(f"{PRODUCTS}/{product['id']}")
    assert product["number"] == "PRD-00001"
    assert (product["status"], product["version"], product["can_manage"]) == ("active", 1, True)
    assert product["category"]["id"] == body["category_id"]
    assert product["unit"]["id"] == body["unit_id"]
    assert product["manufacturer"]["name_en"] == "Synthetic maker"
    values = ("text_value", "number_value", "yes_no_value", "number_unit")
    assert [tuple(each[name] for name in values) for each in product["specifications"]] == [
        (None, "12.500000", None, "bar"),
        ("Steel", None, None, None),
        (None, None, False, None),
    ]
    product_id = uuid.UUID(product["id"])
    assert await audited_actions(stockroom.session, PRODUCT, product_id) == [f"{PRODUCT}.created"]


async def test_a_product_is_entered_once(
    client: httpx.AsyncClient, stockroom: Stockroom, elsewhere: Stockroom, manager: Caller
) -> None:
    maker = await stockroom.manufacturer()
    await stockroom.product(barcode="SYN-1", manufacturer_id=maker, part_number="P-1")
    await elsewhere.product(barcode="SYN-2")
    same = {
        "barcode": {"barcode": "SYN-1"},
        "part_number": {"manufacturer_id": str(maker), "part_number": "P-1"},
    }
    for name, values in same.items():
        taken = await add(client, manager, await stockroom.body(**values))
        assert error_code(taken) == (409, "duplicate_record")
        assert field_errors(taken) == {(name, "not_unique")}
    # Another maker's part, a part of nobody's, and another organization's barcode are free.
    other = str(await stockroom.manufacturer())
    for values in (
        {"manufacturer_id": other, "part_number": "P-1"},
        {"part_number": "P-1"},
        {"barcode": "SYN-2"},
    ):
        free = await add(client, manager, await stockroom.body(**values))
        assert free.status_code == 201, free.text


async def test_what_a_product_names_is_in_use_in_the_organization(
    client: httpx.AsyncClient, stockroom: Stockroom, elsewhere: Stockroom, manager: Caller
) -> None:
    theirs = await stockroom.body(
        category_id=str(await elsewhere.category()),
        unit_id=str(await elsewhere.unit()),
        manufacturer_id=str(await elsewhere.manufacturer()),
    )
    names = ("category_id", "unit_id", "manufacturer_id")
    response = await add(client, manager, theirs)
    assert field_errors(response) == {(name, "invalid_reference") for name in names}
    retired = await stockroom.body(
        category_id=str(await stockroom.category(status="inactive")),
        unit_id=str(await stockroom.unit(status="inactive")),
        manufacturer_id=str(await stockroom.manufacturer(status="inactive")),
    )
    response = await add(client, manager, retired)
    assert field_errors(response) == {(name, "inactive_reference") for name in names}


async def test_what_went_out_of_use_stays_on_a_product(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    category_id = await stockroom.category(status="inactive")
    product_id = await stockroom.product(category_id=category_id)
    kept = await change(client, manager, product_id, category_id=str(category_id), brand="New")
    assert (kept.status_code, kept.json()["brand"]) == (200, "New")


@pytest.mark.parametrize(
    ("values", "errors"),
    [
        ({"name_en": None}, {("name_en", "required"), ("name_ar", "required")}),
        ({"kind": "service", "tracking": "lot"}, {("tracking", "invalid_choice")}),
        ({"barcode": "رمز"}, {("barcode", "invalid_format")}),
    ],
)
async def test_refuses_what_makes_no_sense(
    client: httpx.AsyncClient,
    stockroom: Stockroom,
    manager: Caller,
    values: dict[str, Any],
    errors: set[tuple[str, str]],
) -> None:
    response = await add(client, manager, await stockroom.body(**values))
    assert response.status_code == 422, response.text
    assert field_errors(response) == errors


async def test_what_has_serial_numbers_is_counted_in_whole_units(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    metres, code = str(await stockroom.unit(decimal_places=2)), "inventory.serial_needs_whole_unit"
    refused = await add(client, manager, await stockroom.body(unit_id=metres, tracking="serial"))
    assert error_code(refused) == (409, code)
    by_lot = await add(client, manager, await stockroom.body(unit_id=metres, tracking="lot"))
    assert by_lot.status_code == 201
    # Neither change makes it so afterwards.
    serial = await change(client, manager, by_lot.json()["id"], tracking="serial")
    assert error_code(serial) == (409, code)
    pieces = await stockroom.product(tracking="serial")
    assert error_code(await change(client, manager, pieces, unit_id=metres)) == (409, code)


async def test_a_specification_has_a_label_and_one_value(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    wrong = [
        {"text_value": "Synthetic"},
        {"label_en": "Nothing"},
        {"label_en": "Two", "text_value": "Synthetic", "yes_no_value": True},
        {"label_en": "Unit", "text_value": "Synthetic", "number_unit": "bar"},
        {"label_en": "Fine", "text_value": "Synthetic"},
    ]
    response = await add(client, manager, await stockroom.body(specifications=wrong))
    assert field_errors(response) == {
        ("specifications.0.label_en", "required"),
        ("specifications.0.label_ar", "required"),
        ("specifications.1.text_value", "required"),
        ("specifications.2.yes_no_value", "invalid_choice"),
        ("specifications.3.number_value", "required"),
    }


async def test_a_change_of_specifications_sends_all_of_them(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    product_id = await stockroom.product()
    first = await stockroom.specification(product_id, 1, text_value="Steel")
    second = await stockroom.specification(product_id, 2)
    written = [{"label_en": "Range", "number_value": "10"}]
    changed = await change(client, manager, product_id, specifications=written)
    assert changed.status_code == 200, changed.text
    [only] = changed.json()["specifications"]
    assert (only["id"], only["label_en"], only["text_value"]) == (str(first), "Range", None)
    # The product has changed too, so somebody else's older copy is refused.
    assert changed.json()["version"] == 2
    stale = await change(client, manager, product_id, specifications=[])
    assert error_code(stale) == (409, "version_conflict")
    trail = await audited_actions(stockroom.session, "inventory.product_specification", second)
    assert trail[-1] == "inventory.product_specification.deleted"
    untouched = await change(client, manager, product_id, version=2, brand="Synthetic")
    assert len(untouched.json()["specifications"]) == 1


async def test_finds_what_the_scanner_read(
    client: httpx.AsyncClient, stockroom: Stockroom, reader: Caller
) -> None:
    """Exactly it, commas and case included, also of a product out of use."""
    product_id = await stockroom.product(barcode="Syn,1 2", status="inactive")

    async def scan(code: str) -> httpx.Response:
        return await client.get(BY_BARCODE, params={"code": code}, headers=reader.headers)

    found = (await scan("Syn,1 2")).json()
    assert (found["id"], found["status"], found["can_manage"]) == (
        str(product_id),
        "inactive",
        False,
    )
    for other in ("syn,1 2", "Syn", "1 2"):
        assert error_code(await scan(other)) == (404, "not_found")


async def test_takes_a_product_out_of_use_and_back(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    item = f"{PRODUCTS}/{await stockroom.product()}"

    async def act(action: str, version: int) -> httpx.Response:
        url = f"{item}/actions/{action}"
        return await client.post(url, json={"version": version}, headers=manager.headers)

    assert (await act("deactivate", 1)).json()["status"] == "inactive"
    assert error_code(await act("deactivate", 2)) == (409, "invalid_state_transition")
    assert (await act("activate", 2)).json()["status"] == "active"


async def test_deletes_a_product_with_its_specifications(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    product_id = await stockroom.product()
    await stockroom.specification(product_id, 1)
    item = f"{PRODUCTS}/{product_id}"
    assert (await client.delete(item, headers=manager.headers)).status_code == 204
    assert error_code(await client.get(item, headers=manager.headers)) == (404, "not_found")


async def test_lists_filters_and_searches(
    client: httpx.AsyncClient, stockroom: Stockroom, reader: Caller
) -> None:
    category_id, maker = await stockroom.category(), await stockroom.manufacturer()
    meter = await stockroom.product(
        category_id=category_id, name_ar="مقياس", tracking="serial", part_number="7ME-65"
    )
    cable = await stockroom.product(kind="consumable", manufacturer_id=maker, brand="Zeta")
    old = await stockroom.product(status="inactive")
    assert await listed(client, reader) == [meter, cable, old]
    for params, expected in (
        ({"category_id": str(category_id)}, [meter]),
        ({"manufacturer_id": str(maker)}, [cable]),
        ({"kind": "consumable"}, [cable]),
        ({"tracking": "serial"}, [meter]),
        ({"status": "active", "sort": "-number"}, [cable, meter]),
        ({"q": "مقياس"}, [meter]),
        ({"q": "7me-65"}, [meter]),
        ({"q": "zeta"}, [cable]),
    ):
        assert await listed(client, reader, **params) == expected, params
