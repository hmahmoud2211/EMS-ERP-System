"""Units, manufacturers, and the tree of product categories (D-161)."""

import httpx
import pytest

from app.modules.inventory.models import ProductCategory, UnitOfMeasure
from app.modules.inventory.tests.support import (
    CATEGORIES,
    MANUFACTURERS,
    UNITS,
    Stockroom,
    listed,
)
from app.shared.services.locks import lock_key
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions
from tests.support.locks import held_advisory_locks

each_list = pytest.mark.parametrize("url", [UNITS, MANUFACTURERS, CATEGORIES])


@each_list
async def test_adds_an_entry_and_changes_it(
    client: httpx.AsyncClient, manager: Caller, url: str
) -> None:
    body = {"code": "syn-a", "name_en": "Synthetic", "name_ar": "تجريبي"}
    response = await client.post(url, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    created = response.json()
    assert (created["code"], created["name_ar"], created["status"]) == ("SYN-A", "تجريبي", "active")
    item = f"{url}/{created['id']}"
    assert response.headers["Location"].endswith(item)
    changes = {"version": 1, "name_en": None}
    changed = await client.patch(item, json=changes, headers=manager.headers)
    assert (changed.status_code, changed.json()["name_en"]) == (200, None)
    stale = await client.patch(item, json=changes, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")


@each_list
async def test_an_entry_has_a_code_of_its_own_and_a_name(
    client: httpx.AsyncClient, manager: Caller, url: str
) -> None:
    body = {"code": "SYN-A", "name_en": "Synthetic"}
    await client.post(url, json=body, headers=manager.headers)
    taken = await client.post(url, json=body, headers=manager.headers)
    assert error_code(taken) == (409, "duplicate_record")
    assert field_errors(taken) == {("code", "not_unique")}
    nameless = await client.post(url, json={"code": "SYN-B"}, headers=manager.headers)
    assert field_errors(nameless) == {("name_en", "required"), ("name_ar", "required")}


async def test_an_entry_on_a_product_is_taken_out_of_use_and_not_deleted(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    entries = {
        UNITS: ("unit_id", await stockroom.unit()),
        MANUFACTURERS: ("manufacturer_id", await stockroom.manufacturer()),
        CATEGORIES: ("category_id", await stockroom.category()),
    }
    await stockroom.product(**dict(entries.values()))
    for url, (_, entry_id) in entries.items():
        item = f"{url}/{entry_id}"
        refused = await client.delete(item, headers=manager.headers)
        assert error_code(refused) == (409, "record_in_use")
        retired = await client.post(
            f"{item}/actions/deactivate", json={"version": 1}, headers=manager.headers
        )
        assert retired.json()["status"] == "inactive"


async def test_a_unit_keeps_its_decimal_places(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    unit_id = await stockroom.unit(decimal_places=2)
    changes = {"version": 1, "decimal_places": 0}
    refused = await client.patch(f"{UNITS}/{unit_id}", json=changes, headers=manager.headers)
    assert field_errors(refused) == {("decimal_places", "unknown_field")}
    assert (await stockroom.reload(UnitOfMeasure, unit_id)).decimal_places == 2
    fine = {"code": "SYN-F", "name_en": "Synthetic", "decimal_places": 5}
    too_fine = await client.post(UNITS, json=fine, headers=manager.headers)
    assert field_errors(too_fine) == {("decimal_places", "out_of_range")}


async def test_a_manufacturers_country_exists(client: httpx.AsyncClient, manager: Caller) -> None:
    body = {"code": "SYN-M", "name_en": "Synthetic", "country_code": "ZZ"}
    response = await client.post(MANUFACTURERS, json=body, headers=manager.headers)
    assert field_errors(response) == {("country_code", "invalid_reference")}


async def test_moving_a_category_moves_what_is_under_it(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    sensors, electrical = await stockroom.category(), await stockroom.category()
    flow = await stockroom.category(sensors)
    magnetic = await stockroom.category(flow)
    changes = {"version": 1, "parent_id": str(electrical)}
    moved = await client.patch(f"{CATEGORIES}/{flow}", json=changes, headers=manager.headers)
    assert moved.json()["parent_id"] == str(electrical)
    path = f"/{electrical}/{flow}/{magnetic}/"
    assert (await stockroom.reload(ProductCategory, magnetic)).path == path
    changes = {"version": 2, "parent_id": None}
    await client.patch(f"{CATEGORIES}/{flow}", json=changes, headers=manager.headers)
    assert (await stockroom.reload(ProductCategory, magnetic)).path == f"/{flow}/{magnetic}/"
    actions = await audited_actions(stockroom.session, "inventory.product_category", flow)
    assert actions[-2:] == ["inventory.product_category.updated"] * 2


async def test_a_category_is_never_under_itself(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    top = await stockroom.category()
    below = await stockroom.category(await stockroom.category(top))
    for parent in (top, below):
        changes = {"version": 1, "parent_id": str(parent)}
        refused = await client.patch(f"{CATEGORIES}/{top}", json=changes, headers=manager.headers)
        assert error_code(refused) == (409, "inventory.hierarchy_cycle")


async def test_changes_of_the_tree_run_one_at_a_time(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    """Two moves at once could each be fine, and make a loop together. The test's own transaction
    still holds the lock once the request is done."""
    body = {"code": "SYN-A", "name_en": "Synthetic"}
    await client.post(CATEGORIES, json=body, headers=manager.headers)
    key = lock_key("inventory.product_categories", stockroom.organization_id)
    assert key in await held_advisory_locks(stockroom.session)


async def test_a_new_place_is_a_category_in_use_of_the_organization(
    client: httpx.AsyncClient, stockroom: Stockroom, elsewhere: Stockroom, manager: Caller
) -> None:
    retired = await stockroom.category(status="inactive")
    cases = ((await elsewhere.category(), "invalid_reference"), (retired, "inactive_reference"))
    for parent, code in cases:
        body = {"code": "SYN-A", "name_en": "Synthetic", "parent_id": str(parent)}
        response = await client.post(CATEGORIES, json=body, headers=manager.headers)
        assert field_errors(response) == {("parent_id", code)}


async def test_a_category_goes_out_of_use_after_those_under_it(
    client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller
) -> None:
    top = await stockroom.category()
    below = await stockroom.category(top)

    async def act(category: object, action: str, version: int) -> httpx.Response:
        url = f"{CATEGORIES}/{category}/actions/{action}"
        return await client.post(url, json={"version": version}, headers=manager.headers)

    assert error_code(await act(top, "deactivate", 1)) == (409, "inventory.active_dependents")
    assert (await act(below, "deactivate", 1)).status_code == 200
    assert (await act(top, "deactivate", 1)).status_code == 200
    assert error_code(await act(below, "activate", 2)) == (409, "inventory.parent_inactive")
    assert (await act(top, "activate", 2)).status_code == 200
    assert (await act(below, "activate", 2)).status_code == 200


async def test_lists_the_categories_at_the_top_or_under_one(
    client: httpx.AsyncClient, stockroom: Stockroom, reader: Caller
) -> None:
    top = await stockroom.category(code="A")
    below = await stockroom.category(top, code="B", name_ar="مقاييس التدفق")
    assert await listed(client, reader, CATEGORIES) == [top, below]
    assert await listed(client, reader, CATEGORIES, parent_id__isnull="true") == [top]
    assert await listed(client, reader, CATEGORIES, parent_id=str(top)) == [below]
    assert await listed(client, reader, CATEGORIES, q="التدفق") == [below]
