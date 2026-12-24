"""Stock moved by the services, as a request would, for the tests that need some of it."""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.inventory.enums import MoveKind, ReservationStatus
from app.modules.inventory.models import (
    ProductCost,
    SerialNumber,
    StockMove,
    StockQuant,
    StockReservation,
    StockRevaluation,
)
from app.modules.inventory.permissions import MOVES_CREATE
from app.modules.inventory.schemas.operations import StockIssueCreate, StockReceiptCreate
from app.modules.inventory.services.operations import StockOperations
from app.modules.inventory.tests.support import Stockroom
from app.shared.services.scope import DataScope


async def everything(permission: str) -> Grant:
    return Grant(permission, DataScope.ORGANIZATION)


def access(organization_id: uuid.UUID, user_id: uuid.UUID) -> AccessContext:
    """Who may do everything in the organization, for calling a service directly."""
    grant = Grant(MOVES_CREATE, DataScope.ORGANIZATION)
    return AccessContext(Principal(user_id), organization_id, grant, everything)


def receipt(warehouse_id: uuid.UUID, *lines: dict[str, Any]) -> StockReceiptCreate:
    return StockReceiptCreate.model_validate({"warehouse_id": warehouse_id, "lines": lines})


def issue(warehouse_id: uuid.UUID, *lines: dict[str, Any]) -> StockIssueCreate:
    return StockIssueCreate.model_validate({"warehouse_id": warehouse_id, "lines": lines})


@dataclass(frozen=True)
class Moved:
    warehouse_id: uuid.UUID
    bin_id: uuid.UUID
    other_bin_id: uuid.UUID
    product_id: uuid.UUID
    issue_id: uuid.UUID
    issued_move_id: uuid.UUID
    serial_id: uuid.UUID


async def move_stock(stockroom: Stockroom) -> Moved:
    """Ten of a product came in at 5, and one with a serial number at 100. Four of the ten went
    out again."""
    warehouse_id = await stockroom.warehouse()
    bin_id = await stockroom.location(warehouse_id)
    other_bin_id = await stockroom.location(warehouse_id)
    product_id = await stockroom.product()
    numbered_id = await stockroom.product(tracking="serial")
    person = await stockroom.person()
    caller = access(stockroom.organization_id, person.user_id)
    ten = {"product_id": product_id, "location_id": bin_id, "quantity": Decimal(10)}
    one = {"product_id": numbered_id, "location_id": bin_id, "quantity": Decimal(1)}
    one |= {"serial_numbers": ["SYN-SERIAL-1"], "unit_cost": Decimal(100)}
    await StockOperations(stockroom.session, caller).receive(
        receipt(warehouse_id, ten | {"unit_cost": Decimal(5)}, one)
    )
    issued = await StockOperations(stockroom.session, caller).issue(
        issue(warehouse_id, ten | {"quantity": Decimal(4)})
    )
    issue_id = issued.id
    session = stockroom.session
    moves = select(StockMove.id).where(StockMove.operation_id == issue_id)
    serials = select(SerialNumber.id).where(SerialNumber.product_id == numbered_id)
    return Moved(
        warehouse_id,
        bin_id,
        other_bin_id,
        product_id,
        issue_id,
        (await session.execute(moves)).scalar_one(),
        (await session.execute(serials)).scalar_one(),
    )


async def worth_of(session: AsyncSession, product_id: uuid.UUID) -> Decimal:
    """What all of the product that is on hand is worth."""
    statement = select(ProductCost.value).where(ProductCost.product_id == product_id)
    return (await session.execute(statement)).scalar_one()


async def assert_reconciled(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """What is on hand, and what it is worth, is the sum of the moves (BUSINESS_WORKFLOWS §12)
    and of the costs added since, and what is reserved is the sum of the active reservations."""
    moves = (
        await session.execute(select(StockMove).where(StockMove.organization_id == organization_id))
    ).scalars()
    held: dict[tuple[Any, ...], Decimal] = defaultdict(Decimal)
    quantity: dict[uuid.UUID, Decimal] = defaultdict(Decimal)
    value: dict[uuid.UUID, Decimal] = defaultdict(Decimal)
    for move in moves:
        for location_id, sign in ((move.from_location_id, -1), (move.to_location_id, 1)):
            if location_id is not None:
                key = move.product_id, location_id, move.lot_id, move.serial_id
                held[key] += sign * move.quantity
                quantity[move.product_id] += sign * move.quantity
        if move.kind != MoveKind.TRANSFER:
            came_in = move.to_location_id is not None
            worth = move.value - move.cost_variance if came_in else -move.value
            value[move.product_id] += worth
    mine = StockRevaluation.organization_id == organization_id
    for added in (await session.execute(select(StockRevaluation).where(mine))).scalars():
        value[added.product_id] += added.value
    kept: dict[tuple[Any, ...], Decimal] = defaultdict(Decimal)
    active = select(StockReservation).where(
        StockReservation.organization_id == organization_id,
        StockReservation.status == ReservationStatus.ACTIVE,
    )
    fresh = active.execution_options(populate_existing=True)
    for each in (await session.execute(fresh)).scalars():
        key = each.product_id, each.location_id, each.lot_id, each.serial_id
        kept[key] += each.quantity - each.issued_quantity
    of_bins = StockQuant.organization_id == organization_id
    quants = select(StockQuant).where(of_bins).execution_options(populate_existing=True)
    for quant in (await session.execute(quants)).scalars():
        key = quant.product_id, quant.location_id, quant.lot_id, quant.serial_id
        assert held.pop(key, Decimal(0)) == quant.quantity
        assert kept.pop(key, Decimal(0)) == quant.reserved_quantity
    assert not held
    assert not kept
    of_it = ProductCost.organization_id == organization_id
    costs = select(ProductCost).where(of_it).execution_options(populate_existing=True)
    for cost in (await session.execute(costs)).scalars():
        assert (cost.quantity, cost.value) == (quantity[cost.product_id], value[cost.product_id])
