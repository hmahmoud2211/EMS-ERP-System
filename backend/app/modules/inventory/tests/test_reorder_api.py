"""The points where a product is ordered again (D-163)."""

import uuid
from typing import Any

from app.modules.inventory.tests.floor import Floor, done, made
from app.modules.inventory.tests.support import REORDER_RULES
from tests.support.api import error_code, field_errors


async def rule(floor: Floor, product_id: uuid.UUID, **values: Any) -> Any:
    body = {"product_id": str(product_id), "warehouse_id": str(floor.warehouse_id)}
    body |= {"minimum_quantity": "2", "reorder_point": "5"}
    return await floor.post(REORDER_RULES, body | values)


async def due(floor: Floor) -> list[dict[str, Any]]:
    response = await floor.client.get(f"{REORDER_RULES}/due", headers=floor.caller.headers)
    items: list[dict[str, Any]] = made(response)["items"]
    return items


async def test_what_is_due_is_what_can_be_used(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    damaged = str(await floor.stockroom.location(floor.warehouse_id, holds_damaged=True))
    elsewhere = await floor.stockroom.warehouse()
    done(await floor.receive(product_id, "9", unit_cost="1"))
    made(await rule(floor, product_id, reorder_quantity="20"))
    assert await due(floor) == []
    made(await floor.reserve(product_id, "2"))
    done(await floor.transfer(product_id, "2", to_location_id=damaged))
    [first] = await due(floor)
    assert (first["available_quantity"], first["is_due"], first["below_minimum"]) == (
        "5.0000",
        True,
        False,
    )
    done(await floor.issue(product_id, "4"))
    [now] = await due(floor)
    assert (now["available_quantity"], now["below_minimum"]) == ("1.0000", True)
    # Another warehouse has none at all, and a rule of its own.
    made(await rule(floor, product_id, warehouse_id=str(elsewhere)))
    assert sorted(item["available_quantity"] for item in await due(floor)) == ["0", "1.0000"]


async def test_how_many_are_due_is_counted(floor: Floor) -> None:
    """Home shows the number alone (D-174)."""
    full = await floor.stockroom.product()
    done(await floor.receive(full, "9", unit_cost="1"))
    made(await rule(floor, full))
    for _ in range(2):
        made(await rule(floor, await floor.stockroom.product()))
    response = await floor.client.get(
        f"{REORDER_RULES}/due",
        params={"limit": 1, "include_total": True},
        headers=floor.caller.headers,
    )
    found = made(response)
    assert (len(found["items"]), found["page"]["total"]) == (1, 2)


async def test_the_rules_of_a_rule(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    low = await rule(floor, product_id, reorder_point="1")
    assert field_errors(low) == {("reorder_point", "out_of_range")}
    fine = await rule(floor, product_id, reorder_point="5.5")
    assert field_errors(fine) == {("reorder_point", "invalid_format")}
    service = await rule(floor, await floor.stockroom.product(kind="service"))
    assert field_errors(service) == {("product_id", "invalid_choice")}
    made_one = made(await rule(floor, product_id))
    assert error_code(await rule(floor, product_id)) == (409, "duplicate_record")
    url = f"{REORDER_RULES}/{made_one['id']}"
    headers = floor.caller.headers
    changed = {"version": 1, "minimum_quantity": "6"}
    response = await floor.client.patch(url, json=changed, headers=headers)
    assert field_errors(response) == {("reorder_point", "out_of_range")}
    changed |= {"reorder_point": "6"}
    assert made(await floor.client.patch(url, json=changed, headers=headers))["version"] == 2
    assert (await floor.client.delete(url, headers=headers)).status_code == 204
