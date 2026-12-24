"""Adjustments: asked for by one person, approved by another (SoD-08, D-163)."""

from typing import Any

import pytest

from app.modules.inventory.permissions import ADJUSTMENTS_APPROVE, MOVES_CREATE, VIEW
from app.modules.inventory.tests.floor import Floor, done, made
from app.modules.inventory.tests.support import ADJUSTMENTS, OPERATIONS, SERIALS
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def url_of(record: dict[str, Any]) -> str:
    return f"{ADJUSTMENTS}/{record['id']}"


async def test_stock_moves_once_somebody_else_approves(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "10", unit_cost="3"))
    asked = made(await floor.adjust("damage", floor.line(product_id, "-4"), note="Synthetic"))
    assert asked["status"] == "pending"
    assert asked["operation_id"] is None
    assert await floor.held(product_id) == {floor.here: "10.0000"}
    # Whoever asked holds the permission to approve too, and still doesn't.
    assert error_code(await floor.act(url_of(asked), "approve")) == (403, "inventory.own_request")
    rejected = await floor.act(url_of(asked), "reject", note="Synthetic")
    assert error_code(rejected) == (403, "inventory.own_request")
    approved = made(await floor.act(url_of(asked), "approve", approver, note="Seen"))
    assert (approved["status"], approved["decision_note"]) == ("approved", "Seen")
    assert approved["decided_by"]["id"] == str(approver.user_id)
    assert await floor.held(product_id) == {floor.here: "6.0000"}
    operation = await floor.client.get(
        f"{OPERATIONS}/{approved['operation_id']}", headers=floor.caller.headers
    )
    body = operation.json()
    assert (body["kind"], body["adjustment_id"]) == ("adjustment", asked["id"])
    assert body["moves"][0]["value"]["amount"] == "12.0000"
    again = await floor.act(url_of(asked), "approve", approver)
    assert error_code(again) == (409, "invalid_state_transition")
    await floor.reconciled()


async def test_what_was_found_comes_in_at_the_average_or_at_its_cost(
    floor: Floor, approver: Caller
) -> None:
    known, new = await floor.stockroom.product(), await floor.stockroom.product()
    done(await floor.receive(known, "2", unit_cost="5"))
    nothing_known = await floor.adjust("found", floor.line(new, "1"))
    assert error_code(nothing_known) == (409, "inventory.cost_unknown")
    lines = floor.line(known, "2"), floor.line(new, "3", unit_cost="7")
    asked = made(await floor.adjust("found", *lines))
    assert asked["lines"][1]["unit_cost"] == {"amount": "7.0000", "currency": "EGP"}
    made(await floor.act(url_of(asked), "approve", approver))
    assert (await floor.average(known), await floor.average(new)) == ("5.0000", "7.0000")
    assert await floor.held(known) == {floor.here: "4.0000"}
    await floor.reconciled()


async def test_an_item_that_lies_in_another_bin(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product(tracking="serial")
    done(await floor.receive(product_id, "1", serial_numbers=["SYN-1"], unit_cost="9"))
    there = floor.line(product_id, "1", serial_number="SYN-1", location_id=str(floor.there))
    in_two_places = await floor.adjust("found", there)
    assert error_code(in_two_places) == (409, "inventory.serial_known")
    here = floor.line(product_id, "-1", serial_number="SYN-1")
    asked = made(await floor.adjust("correction", there, here))
    made(await floor.act(url_of(asked), "approve", approver))
    assert await floor.held(product_id) == {floor.there: "1.0000"}
    await floor.reconciled()


async def test_a_scrapped_item_is_gone_until_it_is_found(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product(tracking="serial")
    done(await floor.receive(product_id, "1", serial_numbers=["SYN-1"], unit_cost="9"))

    async def status() -> str:
        params = {"product_id": str(product_id)}
        found = await floor.client.get(SERIALS, params=params, headers=floor.caller.headers)
        value: str = found.json()["items"][0]["status"]
        return value

    for reason, quantity, after in (("loss", "-1", "scrapped"), ("found", "1", "in_stock")):
        line = floor.line(product_id, quantity, serial_number="SYN-1")
        asked = made(await floor.adjust(reason, line))
        made(await floor.act(url_of(asked), "approve", approver))
        assert await status() == after
    await floor.reconciled()


@pytest.mark.parametrize(
    ("reason", "values", "error"),
    [
        ("damage", {"quantity": "1"}, ("lines.0.quantity", "invalid_choice")),
        ("loss", {"quantity": "1"}, ("lines.0.quantity", "invalid_choice")),
        ("found", {"quantity": "-1"}, ("lines.0.quantity", "invalid_choice")),
        ("correction", {"quantity": "0"}, ("lines.0.quantity", "out_of_range")),
        ("count", {"quantity": "1"}, ("reason", "invalid_choice")),
        ("loss", {"quantity": "-1", "unit_cost": "1"}, ("lines.0.unit_cost", "invalid_choice")),
        ("loss", {"quantity": "-0.5"}, ("lines.0.quantity", "invalid_format")),
    ],
)
async def test_what_an_adjustment_says(
    floor: Floor, reason: str, values: dict[str, str], error: tuple[str, str]
) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    response = await floor.adjust(reason, floor.line(product_id, "1") | values)
    assert error_code(response)[0] == 422
    assert field_errors(response) == {error}


async def test_the_stock_is_checked_when_asked_and_when_approved(
    floor: Floor, approver: Caller
) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    too_much = await floor.adjust("loss", floor.line(product_id, "-6"))
    assert error_code(too_much) == (409, "insufficient_stock")
    asked = made(await floor.adjust("loss", floor.line(product_id, "-5")))
    # Asking holds nothing back.
    done(await floor.issue(product_id, "1"))
    refused = await floor.act(url_of(asked), "approve", approver)
    assert error_code(refused) == (409, "insufficient_stock")
    record = await floor.client.get(url_of(asked), headers=floor.caller.headers)
    assert record.json()["status"] == "pending"
    made(await floor.act(url_of(asked), "reject", approver, note="Count it again"))
    assert await floor.held(product_id) == {floor.here: "4.0000"}
    await floor.reconciled()


async def test_only_whoever_asked_withdraws_it(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    asked = made(await floor.adjust("loss", floor.line(product_id, "-1")))
    refused = await floor.act(url_of(asked), "cancel", approver)
    assert error_code(refused) == (403, "inventory.not_own_request")
    assert made(await floor.act(url_of(asked), "cancel"))["status"] == "cancelled"


async def test_costs_are_for_those_who_see_them(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product()
    keeper = floor.stockroom.caller(await floor.stockroom.person(), VIEW, MOVES_CREATE)
    line = floor.line(product_id, "1", unit_cost="7")
    body = floor.body(line, reason="found")
    assert error_code(await floor.post(ADJUSTMENTS, body, keeper)) == (403, "permission_denied")
    asked = made(await floor.post(ADJUSTMENTS, body))
    seen = await floor.client.get(url_of(asked), headers=keeper.headers)
    assert "unit_cost" not in seen.json()["lines"][0]


async def test_a_branchs_approver_decides_on_the_branchs_own(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "5", unit_cost="1"))
    asked = made(await floor.adjust("loss", floor.line(product_id, "-1")))
    codes = VIEW, ADJUSTMENTS_APPROVE
    elsewhere_id = await floor.stockroom.branch()
    theirs = floor.stockroom.branch_caller(await floor.stockroom.person(), elsewhere_id, *codes)
    refused = await floor.post(f"{url_of(asked)}/actions/approve", {"version": 1}, theirs)
    assert error_code(refused) == (404, "not_found")
    own_id = floor.stockroom.staff.records.branch_id
    ours = floor.stockroom.branch_caller(await floor.stockroom.person(), own_id, *codes)
    assert made(await floor.act(url_of(asked), "approve", ours))["status"] == "approved"
