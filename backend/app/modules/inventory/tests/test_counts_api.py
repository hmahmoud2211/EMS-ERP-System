"""Counts, and the adjustments that come of them (D-163)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from app.modules.inventory.tests.floor import Floor, done, made
from app.modules.inventory.tests.support import ADJUSTMENTS, COUNTS
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def begin(floor: Floor, **values: Any) -> str:
    """The URL of a new count of the warehouse."""
    body = {"warehouse_id": str(floor.warehouse_id)} | values
    return f"{COUNTS}/{made(await floor.post(COUNTS, body))['id']}"


def saw(floor: Floor, product_id: uuid.UUID, quantity: str, **values: Any) -> dict[str, Any]:
    place = {"product_id": str(product_id), "location_id": str(floor.here)}
    return place | {"counted_quantity": quantity} | values


async def put(floor: Floor, url: str, *lines: dict[str, Any]) -> Any:
    return await floor.client.put(
        f"{url}/lines", json={"lines": list(lines)}, headers=floor.caller.headers
    )


async def lines_of(floor: Floor, url: str) -> list[dict[str, Any]]:
    response = await floor.client.get(f"{url}/lines", headers=floor.caller.headers)
    items: list[dict[str, Any]] = made(response)["items"]
    return items


async def test_what_differs_waits_for_somebody_else(floor: Floor, approver: Caller) -> None:
    short, right, more = [await floor.stockroom.product() for _ in range(3)]
    for each in (short, right, more):
        done(await floor.receive(each, "10", unit_cost="2"))
    url = await begin(floor)
    assert error_code(await floor.act(url, "complete")) == (409, "inventory.count_incomplete")
    seen = saw(floor, short, "7"), saw(floor, right, "10"), saw(floor, more, "11")
    [first, *_] = made(await put(floor, url, *seen))["lines"]
    # Nobody counts to the ledger.
    assert (first["counted_quantity"], first["expected_quantity"]) == ("7.0000", None)
    completed = made(await floor.act(url, "complete"))
    assert (completed["line_count"], completed["counted_line_count"]) == (3, 3)
    assert {line["expected_quantity"] for line in await lines_of(floor, url)} == {"10.0000"}
    adjustment = f"{ADJUSTMENTS}/{completed['adjustment']['id']}"
    record = (await floor.client.get(adjustment, headers=floor.caller.headers)).json()
    assert record["reason"] == "count"
    assert sorted(line["quantity"] for line in record["lines"]) == ["-3.0000", "1.0000"]
    refused = await floor.act(adjustment, "approve")
    assert error_code(refused) == (403, "inventory.own_request")
    made(await floor.act(adjustment, "approve", approver))
    assert await floor.held(short) == {floor.here: "7.0000"}
    assert await floor.held(more) == {floor.here: "11.0000"}
    await floor.reconciled()


async def test_the_warehouse_goes_on_working(floor: Floor, approver: Caller) -> None:
    """What moves after a line is counted is no difference."""
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "10", unit_cost="1"))
    url = await begin(floor)
    done(await floor.issue(product_id, "2"))
    made(await put(floor, url, saw(floor, product_id, "7")))  # Of 8: one is missing.
    done(await floor.issue(product_id, "3"))
    completed = made(await floor.act(url, "complete"))
    made(await floor.act(f"{ADJUSTMENTS}/{completed['adjustment']['id']}", "approve", approver))
    assert await floor.held(product_id) == {floor.here: "4.0000"}
    await floor.reconciled()


async def test_a_count_without_differences_asks_for_nothing(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "3", unit_cost="1"))
    url = await begin(floor)
    made(await put(floor, url, saw(floor, product_id, "2")))
    made(await put(floor, url, saw(floor, product_id, "3")))  # Looked again.
    completed = made(await floor.act(url, "complete"))
    assert (completed["status"], completed["adjustment"]) == ("completed", None)
    late = await put(floor, url, saw(floor, product_id, "1"))
    assert error_code(late) == (409, "invalid_state_transition")


async def test_one_count_at_a_time_until_its_differences_are_decided_on(
    floor: Floor, approver: Caller
) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "3", unit_cost="1"))
    url = await begin(floor)
    body = {"warehouse_id": str(floor.warehouse_id)}
    in_progress = 409, "inventory.count_in_progress"
    assert error_code(await floor.post(COUNTS, body)) == in_progress
    made(await put(floor, url, saw(floor, product_id, "1")))
    completed = made(await floor.act(url, "complete"))
    assert error_code(await floor.post(COUNTS, body)) == in_progress
    adjustment = f"{ADJUSTMENTS}/{completed['adjustment']['id']}"
    made(await floor.act(adjustment, "reject", approver, note="Count it again"))
    again = await begin(floor)
    made(await floor.act(again, "cancel"))
    await begin(floor)


async def test_some_bins_only(floor: Floor) -> None:
    here, there = await floor.stockroom.product(), await floor.stockroom.product()
    done(await floor.receive(here, "1", unit_cost="1"))
    done(await floor.receive(there, "1", unit_cost="1", location_id=str(floor.there)))
    url = await begin(floor, location_ids=[str(floor.there)])
    assert [line["product"]["id"] for line in await lines_of(floor, url)] == [str(there)]
    made(await floor.act(url, "cancel"))
    other = await floor.stockroom.location(await floor.stockroom.warehouse())
    body = {"warehouse_id": str(floor.warehouse_id), "location_ids": [str(other)]}
    response = await floor.post(COUNTS, body)
    assert field_errors(response) == {("location_ids.0", "invalid_reference")}


async def test_lots_and_numbered_items_are_counted_by_their_labels(
    floor: Floor, approver: Caller
) -> None:
    lots = await floor.stockroom.product(tracking="lot")
    items = await floor.stockroom.product(tracking="serial")
    done(await floor.receive(lots, "5", lot_number="L-1", unit_cost="1"))
    done(await floor.receive(items, "1", serial_numbers=["S-1"], unit_cost="1"))
    url = await begin(floor)
    assert len(await lines_of(floor, url)) == 2
    two = await put(floor, url, saw(floor, items, "2", serial_number="S-1"))
    assert field_errors(two) == {("lines.0.counted_quantity", "out_of_range")}
    twice = saw(floor, lots, "4", lot_number="L-1")
    assert field_errors(await put(floor, url, twice, twice)) == {("lines.1", "not_unique")}
    # The item lies in the other bin, and there is a lot that nobody knew.
    seen = (
        saw(floor, lots, "5", lot_number="L-1"),
        saw(floor, lots, "2", lot_number="L-2"),
        saw(floor, items, "0", serial_number="S-1"),
        saw(floor, items, "1", serial_number="S-1", location_id=str(floor.there)),
    )
    made(await put(floor, url, *seen))
    completed = made(await floor.act(url, "complete"))
    made(await floor.act(f"{ADJUSTMENTS}/{completed['adjustment']['id']}", "approve", approver))
    assert await floor.held(items) == {floor.there: "1.0000"}
    await floor.reconciled()


async def test_a_line_that_cannot_be_put_right_is_named(floor: Floor) -> None:
    """The first of a product has no cost yet: a receipt or a find states one."""
    url = await begin(floor)
    [line] = made(await put(floor, url, saw(floor, await floor.stockroom.product(), "1")))["lines"]
    response = await floor.act(url, "complete")
    assert error_code(response) == (409, "inventory.cost_unknown")
    assert field_errors(response) == {(f"lines.{line['id']}.unit_cost", "required")}
    current = await floor.client.get(url, headers=floor.caller.headers)
    assert current.json()["status"] == "open"


def at(moment: datetime) -> str:
    return moment.isoformat()


async def put_right(floor: Floor, url: str, *lines: dict[str, Any]) -> dict[str, Any]:
    [line, *_] = made(await put(floor, url, *lines))["lines"]
    found: dict[str, Any] = line
    return found


async def test_whoever_looked_last_is_right_whenever_it_arrives(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    url = await begin(floor)
    earlier, later = datetime.now(UTC), datetime.now(UTC) + timedelta(milliseconds=1)
    seen = saw(floor, product_id, "5", counted_at=at(later))
    assert (await put_right(floor, url, seen))["counted_quantity"] == "5.0000"
    late = await put_right(floor, url, saw(floor, product_id, "2", counted_at=at(earlier)))
    assert late["counted_quantity"] == "5.0000"
    # Sent again, as a phone does that heard no answer.
    assert (await put_right(floor, url, seen))["counted_at"] == late["counted_at"]
    assert (await put_right(floor, url, saw(floor, product_id, "4")))["counted_quantity"] == (
        "4.0000"
    )


async def test_a_line_carries_what_a_phone_needs_to_find_it(floor: Floor) -> None:
    done(await floor.receive(await floor.stockroom.product(), "1", unit_cost="1"))
    [line] = await lines_of(floor, await begin(floor))
    assert line["product"]["tracking"] == "none"
    assert "barcode" in line["product"]


async def test_nothing_is_counted_before_the_count_or_after_now(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    url = await begin(floor)
    for minutes in (-5, 5):
        wrong = at(datetime.now(UTC) + timedelta(minutes=minutes))
        response = await put(floor, url, saw(floor, product_id, "0", counted_at=wrong))
        assert field_errors(response) == {("lines.0.counted_at", "out_of_range")}
    # A clock that is a little off.
    near = at(datetime.now(UTC) + timedelta(minutes=1))
    line = await put_right(floor, url, saw(floor, product_id, "0", counted_at=near))
    assert datetime.fromisoformat(line["counted_at"]) <= datetime.now(UTC)
