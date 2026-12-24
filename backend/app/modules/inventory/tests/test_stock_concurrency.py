"""Races over the same stock, with real commits on separate connections (D-162).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import create_engine, delete, pool, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.inventory.models import InventoryCount, ProductCost, StockMove, StockOperation
from app.modules.inventory.schemas.adjustments import StockAdjustmentCreate
from app.modules.inventory.schemas.counts import CountLinesPut, InventoryCountCreate
from app.modules.inventory.schemas.operations import StockReturnCreate, StockTransferCreate
from app.modules.inventory.schemas.requests import ApproveRequest
from app.modules.inventory.schemas.reservations import StockReservationCreate
from app.modules.inventory.services.adjustments import AdjustmentService
from app.modules.inventory.services.count_lines import CountLines
from app.modules.inventory.services.counts import CountService
from app.modules.inventory.services.operations import StockOperations
from app.modules.inventory.services.reservations import ReservationService
from app.modules.inventory.services.returns import StockReturns
from app.modules.inventory.services.warehouses import StorageLocationService
from app.modules.inventory.tests.stocked import access, assert_reconciled, issue, receipt
from app.modules.inventory.tests.support import Stockroom
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration
from tests.support.access import GrantTable
from tests.support.database import DatabaseUrls
from tests.support.purge import purge


def empty_ledger(database: DatabaseUrls, organization_id: uuid.UUID) -> None:
    """Deletes one organization's moves, as the owner of the tables, in one transaction."""
    engine = create_engine(database.owner_url, poolclass=pool.NullPool)
    with engine.begin() as connection:
        for model in (StockMove, StockOperation):
            table = model.__tablename__
            connection.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER USER"))
            connection.execute(delete(model).where(model.organization_id == organization_id))
            connection.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER USER"))
    engine.dispose()


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    caller: AccessContext
    approver: AccessContext
    warehouse_id: uuid.UUID
    here: uuid.UUID
    there: uuid.UUID
    products: tuple[uuid.UUID, uuid.UUID]
    numbered_id: uuid.UUID

    def line(self, product_id: uuid.UUID, quantity: int, **values: Any) -> dict[str, Any]:
        line = {"product_id": product_id, "quantity": Decimal(quantity), "location_id": self.here}
        return line | values

    async def receive(self, *lines: dict[str, Any]) -> StockOperation:
        async with self.sessions() as session:
            payload = receipt(self.warehouse_id, *lines)
            return await StockOperations(session, self.caller).receive(payload)

    async def issue(self, *lines: dict[str, Any]) -> StockOperation:
        async with self.sessions() as session:
            payload = issue(self.warehouse_id, *lines)
            return await StockOperations(session, self.caller).issue(payload)

    async def transfer(self, quantity: int, origin: uuid.UUID, to: uuid.UUID) -> StockOperation:
        line = {"product_id": self.products[0], "quantity": Decimal(quantity)}
        line |= {"from_location_id": origin, "to_location_id": to}
        body = {"warehouse_id": self.warehouse_id, "to_warehouse_id": self.warehouse_id}
        payload = StockTransferCreate.model_validate(body | {"lines": [line]})
        async with self.sessions() as session:
            return await StockOperations(session, self.caller).transfer(payload)

    async def give_back(self, move_id: uuid.UUID, quantity: int) -> StockOperation:
        line = {"move_id": move_id, "quantity": Decimal(quantity), "location_id": self.here}
        payload = StockReturnCreate.model_validate(
            {"warehouse_id": self.warehouse_id, "lines": [line]}
        )
        async with self.sessions() as session:
            return await StockReturns(session, self.caller).give_back(payload)

    async def reserve(self, quantity: int) -> uuid.UUID:
        line = self.line(self.products[0], quantity, note="Synthetic")
        payload = StockReservationCreate.model_validate(line)
        async with self.sessions() as session:
            service = ReservationService(session, self.caller)
            return (await service.create(payload, ModuleRegistry(), Configuration({}))).id

    async def release(self, reservation_id: uuid.UUID) -> None:
        async with self.sessions() as session:
            await ReservationService(session, self.caller).release(reservation_id, 1)

    async def lose(self, quantity: int) -> uuid.UUID:
        """Asked for, and waiting."""
        line = self.line(self.products[0], -quantity)
        body = {"warehouse_id": self.warehouse_id, "reason": "loss", "lines": [line]}
        async with self.sessions() as session:
            payload = StockAdjustmentCreate.model_validate(body)
            return (await AdjustmentService(session, self.caller).create(payload)).id

    async def approve(self, adjustment_id: uuid.UUID) -> None:
        async with self.sessions() as session:
            service = AdjustmentService(session, self.approver)
            await service.approve(adjustment_id, ApproveRequest(version=1))

    async def count(self) -> InventoryCount:
        async with self.sessions() as session:
            payload = InventoryCountCreate(warehouse_id=self.warehouse_id)
            return await CountService(session, self.caller).create(payload)

    async def saw(self, count_id: uuid.UUID, *lines: dict[str, Any]) -> list[Decimal | None]:
        """What the ledger had of each."""
        async with self.sessions() as session:
            payload = CountLinesPut.model_validate({"lines": lines})
            _, saved = await CountLines(session, self.caller).put(count_id, payload)
            return [line.expected_quantity for line in saved]

    async def on_hand(self) -> list[Decimal]:
        async with self.sessions() as session:
            await assert_reconciled(session, self.caller.organization_id)
            statement = select(ProductCost.quantity).where(
                ProductCost.product_id.in_(self.products)
            )
            return sorted((await session.execute(statement)).scalars())


@pytest.fixture
async def race(db_engine: AsyncEngine, test_database: DatabaseUrls) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        stockroom = Stockroom(setup, Staff(setup, factories, org), GrantTable())
        person, other = await stockroom.person(), await stockroom.person()
        warehouse_id = await stockroom.warehouse()
        race = Race(
            sessions,
            access(org.organization_id, person.user_id),
            access(org.organization_id, other.user_id),
            warehouse_id,
            await stockroom.location(warehouse_id),
            await stockroom.location(warehouse_id),
            (await stockroom.product(), await stockroom.product()),
            await stockroom.product(tracking="serial"),
        )
    try:
        yield race
    finally:
        empty_ledger(test_database, org.organization_id)
        await purge(sessions, org.organization_id, [org.user_id, person.user_id, other.user_id])


async def outcomes(*attempts: Coroutine[Any, Any, Any]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_the_last_of_it_is_taken_once(race: Race) -> None:
    first, second = race.products
    cost = {"unit_cost": Decimal(3)}
    await race.receive(race.line(first, 5, **cost), race.line(second, 5, **cost))
    result = await outcomes(*[race.issue(race.line(first, 2)) for _ in range(4)])
    assert result == ["done", "done", "insufficient_stock", "insufficient_stock"]
    assert await race.on_hand() == [1, 5]


async def test_the_first_receipts_of_a_product_at_once(race: Race) -> None:
    first, second = race.products
    receipts = [race.receive(race.line(first, 1, unit_cost=Decimal(n))) for n in (1, 2, 3)]
    assert await outcomes(*receipts) == ["done"] * 3
    assert await race.on_hand() == [3]
    assert second != first


async def test_operations_on_the_same_products_never_wait_for_each_other(race: Race) -> None:
    """The lines name them in opposite orders."""
    one, two = (race.line(each, 1) for each in race.products)
    cost = {"unit_cost": Decimal(1)}
    await race.receive(one | cost | {"quantity": Decimal(9)}, two | cost | {"quantity": Decimal(9)})
    pairs = [race.issue(*lines) for _ in range(3) for lines in ((one, two), (two, one))]
    assert await outcomes(*pairs) == ["done"] * 6
    assert await race.on_hand() == [3, 3]


async def test_transfers_both_ways_and_issues(race: Race) -> None:
    first, _ = race.products
    await race.receive(race.line(first, 4, unit_cost=Decimal(1)))
    await race.transfer(2, race.here, race.there)
    moves = [
        *(race.transfer(1, race.here, race.there) for _ in range(2)),
        *(race.transfer(1, race.there, race.here) for _ in range(2)),
        *(race.issue(race.line(first, 1)) for _ in range(2)),
    ]
    result = await outcomes(*moves)
    assert set(result) <= {"done", "insufficient_stock"}
    [left] = await race.on_hand()
    assert left >= 2


async def test_one_item_goes_out_once_and_comes_in_once(race: Race) -> None:
    item = race.line(race.numbered_id, 1, serial_numbers=["SYN-1"])
    cost = {"unit_cost": Decimal(1)}
    twice = await outcomes(race.receive(item | cost), race.receive(item | cost))
    assert twice == ["done", "inventory.serial_known"]
    assert await outcomes(race.issue(item), race.issue(item)) == ["done", "insufficient_stock"]


async def test_an_issue_is_returned_once(race: Race) -> None:
    first, _ = race.products
    await race.receive(race.line(first, 2, unit_cost=Decimal(1)))
    operation = await race.issue(race.line(first, 2))
    async with race.sessions() as session:
        move = select(StockMove.id).where(StockMove.operation_id == operation.id)
        move_id = (await session.execute(move)).scalar_one()
    result = await outcomes(race.give_back(move_id, 2), race.give_back(move_id, 2))
    assert result == ["done", "inventory.return_exceeds_issue"]
    assert await race.on_hand() == [2]


async def test_nothing_arrives_in_a_bin_that_goes_out_of_use(race: Race) -> None:
    first, _ = race.products

    async def close() -> None:
        async with race.sessions() as session:
            await StorageLocationService(session, race.caller).set_status(race.here, "inactive", 1)

    result = await outcomes(close(), race.receive(race.line(first, 1, unit_cost=Decimal(1))))
    assert result in (["done", "inventory.holds_stock"], ["done", "validation_error"])


async def test_what_is_free_is_reserved_or_issued_once(race: Race) -> None:
    first, _ = race.products
    await race.receive(race.line(first, 3, unit_cost=Decimal(1)))
    attempts = [race.reserve(2), race.reserve(2), race.issue(race.line(first, 2))]
    assert await outcomes(*attempts) == ["done", "insufficient_stock", "insufficient_stock"]
    await race.on_hand()


async def test_a_reservation_is_issued_or_released(race: Race) -> None:
    first, _ = race.products
    await race.receive(race.line(first, 2, unit_cost=Decimal(1)))
    reservation_id = await race.reserve(2)
    line = race.line(first, 2, reservation_id=reservation_id)
    result = await outcomes(race.issue(line), race.issue(line), race.release(reservation_id))
    assert result.count("done") == 1
    await race.on_hand()


async def test_an_adjustment_is_carried_out_once(race: Race) -> None:
    first, _ = race.products
    await race.receive(race.line(first, 9, unit_cost=Decimal(1)))
    adjustment_id = await race.lose(2)
    result = await outcomes(*[race.approve(adjustment_id) for _ in range(3)])
    assert result == ["done", "version_conflict", "version_conflict"]
    assert await race.on_hand() == [7]


async def test_two_counts_of_a_warehouse_never_begin_together(race: Race) -> None:
    result = await outcomes(*[race.count() for _ in range(3)])
    assert result == ["done", *["inventory.count_in_progress"] * 2]


async def test_what_was_seen_without_a_network_is_compared_with_that_moment(race: Race) -> None:
    """Stock moved between looking and arriving (D-165). Here and not beside the other counts, as
    every move needs a time of its own, which a transaction gives it."""
    first, second = race.products
    cost = {"unit_cost": Decimal(1)}
    await race.receive(race.line(first, 10, **cost))
    count = await race.count()
    await race.issue(race.line(first, 1))
    between = (await race.receive(race.line(first, 2))).created_at + timedelta(microseconds=1)
    await asyncio.sleep(0.01)
    item = race.line(race.numbered_id, 1, serial_numbers=["SYN-1"])
    await race.receive(race.line(second, 5, **cost), item | cost)
    await race.issue(race.line(first, 3))
    await race.transfer(4, race.here, race.there)

    def seen(product_id: uuid.UUID, place: uuid.UUID, **values: Any) -> dict[str, Any]:
        line = {"product_id": product_id, "location_id": place, "counted_quantity": Decimal(1)}
        return line | {"counted_at": between} | values

    one = {"serial_number": "SYN-1"}
    places = seen(first, race.here), seen(first, race.there), seen(second, race.here)
    then = await race.saw(count.id, *places, seen(race.numbered_id, race.here, **one))
    assert then == [11, 0, 0, 0]
    at_once = [line | {"counted_at": None} for line in places]
    now = await race.saw(
        count.id, *at_once, seen(race.numbered_id, race.here, counted_at=None, **one)
    )
    assert now == [4, 4, 5, 1]
