"""The audited exception to negative stock (D-163)."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.inventory.permissions import NEGATIVE_STOCK_FLAG
from app.modules.inventory.tests.controlled import control_stock
from app.modules.inventory.tests.floor import Floor, done, made
from app.modules.inventory.tests.stocked import move_stock
from app.modules.inventory.tests.support import (
    EXCEPTIONS,
    LOCATIONS,
    MODULES,
    Stockroom,
    switched_on,
)
from app.shared.models.audit import AuditEvent
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

NO_STOCK = (409, "insufficient_stock")


async def ask(floor: Floor, product_id: uuid.UUID, quantity: str, **values: Any) -> Any:
    body = floor.line(product_id, quantity, reason="The delivery note is late") | values
    return await floor.post(EXCEPTIONS, body)


async def test_issues_go_below_zero_as_far_as_was_approved(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "2", unit_cost="10"))
    asked = made(await ask(floor, product_id, "3"))
    url = f"{EXCEPTIONS}/{asked['id']}"
    assert error_code(await floor.issue(product_id, "3")) == NO_STOCK
    assert error_code(await floor.act(url, "approve")) == (403, "inventory.own_request")
    made(await floor.act(url, "approve", approver))
    assert error_code(await floor.issue(product_id, "6")) == NO_STOCK
    # Only an issue does: a transfer moves what is there.
    assert error_code(await floor.transfer(product_id, "3")) == NO_STOCK
    assert done(await floor.issue(product_id, "5"))["value"]["amount"] == "50.0000"
    assert await floor.held(product_id) == {floor.here: "-3.0000"}
    assert error_code(await floor.issue(product_id, "1")) == NO_STOCK
    await floor.reconciled()
    # The delivery cost more: what went out before it came carries its own cost.
    late = done(await floor.receive(product_id, "5", unit_cost="12"))
    assert late["cost_variance"]["amount"] == "6.0000"
    assert await floor.average(product_id) == "12.0000"
    await floor.reconciled()
    made(await floor.act(url, "close", approver))
    assert error_code(await floor.issue(product_id, "3")) == NO_STOCK


async def test_it_stays_while_the_bin_is_below_zero(floor: Floor, approver: Caller) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "1", unit_cost="1"))
    asked = made(await ask(floor, product_id, "2"))
    url = f"{EXCEPTIONS}/{asked['id']}"
    made(await floor.act(url, "approve", approver))
    done(await floor.issue(product_id, "2"))
    closed = await floor.act(url, "close", approver)
    assert error_code(closed) == (409, "inventory.still_negative")
    second = await ask(floor, product_id, "9")
    assert error_code(second) == (409, "duplicate_record")


async def test_a_bin_with_an_exception_stays_in_use(floor: Floor, approver: Caller) -> None:
    asked = made(await ask(floor, await floor.stockroom.product(), "1"))
    made(await floor.act(f"{EXCEPTIONS}/{asked['id']}", "approve", approver))
    response = await floor.act(f"{LOCATIONS}/{floor.here}", "deactivate")
    assert error_code(response) == (409, "inventory.holds_stock")


async def test_where_there_is_none(floor: Floor) -> None:
    numbered = await floor.stockroom.product(tracking="serial")
    assert field_errors(await ask(floor, numbered, "1")) == {("product_id", "invalid_choice")}
    product_id = await floor.stockroom.product()
    damaged = await floor.stockroom.location(floor.warehouse_id, holds_damaged=True)
    response = await ask(floor, product_id, "1", location_id=str(damaged))
    assert field_errors(response) == {("location_id", "invalid_choice")}


async def test_what_was_never_in_stock_has_no_cost_to_go_out_at(
    floor: Floor, approver: Caller
) -> None:
    product_id = await floor.stockroom.product()
    asked = made(await ask(floor, product_id, "5"))
    made(await floor.act(f"{EXCEPTIONS}/{asked['id']}", "approve", approver))
    assert error_code(await floor.issue(product_id, "1")) == NO_STOCK


async def test_without_the_organizations_flag_there_is_none(
    stockroom: Stockroom,
    manager: Caller,
    settings: Settings,
    db_session: AsyncSession,
    grants: GrantTable,
) -> None:
    moved = await move_stock(stockroom)
    known = await control_stock(stockroom, moved)

    def off(registry: ModuleRegistry) -> None:
        switched_on(registry)
        registry.feature_flags[NEGATIVE_STOCK_FLAG.key] = NEGATIVE_STOCK_FLAG

    async with module_client(settings, db_session, grants, *MODULES, extend=off) as client:
        places = moved.warehouse_id, moved.bin_id, moved.other_bin_id
        floor = Floor(client, stockroom, manager, *places)
        refused = 409, "inventory.negative_stock_off"
        assert error_code(await ask(floor, await stockroom.product(), "1")) == refused
        assert error_code(await floor.act(f"{EXCEPTIONS}/{known.exception_id}", "approve")) == (
            refused
        )
        # What was approved before holds nothing either.
        there = str(moved.other_bin_id)
        assert error_code(await floor.issue(moved.product_id, "1", location_id=there)) == NO_STOCK
    assert not NEGATIVE_STOCK_FLAG.default


async def test_the_trail_tells_who_asked_and_who_approved(floor: Floor, approver: Caller) -> None:
    asked = made(await ask(floor, await floor.stockroom.product(), "1"))
    made(await floor.act(f"{EXCEPTIONS}/{asked['id']}", "approve", approver))
    statement = select(AuditEvent).where(
        AuditEvent.entity_type == "inventory.negative_stock_exception",
        AuditEvent.entity_id == uuid.UUID(asked["id"]),
    )
    events = (await floor.stockroom.session.execute(statement)).scalars().all()
    actors = {event.actor_user_id for event in events}
    assert actors == {floor.caller.user_id, approver.user_id}
