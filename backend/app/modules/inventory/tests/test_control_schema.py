"""Database rules of reservations, adjustments, exceptions, counts, and reorder rules
(DATABASE_SCHEMA §20, D-163): what the services see to, held once more."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest

from app.modules.inventory.models import (
    InventoryCount,
    NegativeStockException,
    ReorderRule,
    StockAdjustment,
    StockReservation,
)
from app.modules.inventory.tests.stocked import Moved, move_stock
from app.modules.inventory.tests.support import Stockroom
from tests.support.constraints import violated_constraint

ONE = Decimal(1)


@pytest.fixture
async def moved(stockroom: Stockroom) -> Moved:
    return await move_stock(stockroom)


async def test_nobody_decides_on_their_own_request(stockroom: Stockroom, moved: Moved) -> None:
    person, other = await stockroom.person(), await stockroom.person()
    asked = {"requested_by_id": person.user_id, "status": "approved"}
    decided = {"decided_by_id": person.user_id, "decided_at": datetime.now(UTC)}
    adjustment = {"number": "SYN-1", "warehouse_id": moved.warehouse_id, "reason": "loss"}
    place = {"product_id": moved.product_id, "location_id": moved.bin_id, "quantity": ONE}
    exception = place | {"reason": "Synthetic"}
    for model, values, table in (
        (StockAdjustment, adjustment, "stock_adjustments"),
        (NegativeStockException, exception, "negative_stock_exceptions"),
    ):

        async def broken(model: Any = model, **values: Any) -> str:
            record = model(**stockroom.ids(), **values)
            return await violated_constraint(stockroom.session, record)

        assert await broken(**values, **asked, **decided) == f"ck_{table}_decided_by_another"
        nobody = f"ck_{table}_decided_by_somebody"
        assert await broken(**values, **asked) == nobody
        early = asked | {"status": "pending"} | decided | {"decided_by_id": other.user_id}
        assert await broken(**values, **early) == nobody


async def test_reservation_rules(stockroom: Stockroom, moved: Moved) -> None:
    async def broken(**values: Any) -> str:
        place = {"product_id": moved.product_id, "location_id": moved.bin_id, "quantity": ONE}
        record = StockReservation(**stockroom.ids(), **(place | {"note": "Synthetic"} | values))
        name = await violated_constraint(stockroom.session, record)
        return name.removeprefix("ck_stock_reservations_")

    assert await broken(quantity=Decimal(0), status="consumed") == "quantity_positive"
    assert await broken(issued_quantity=Decimal(2)) == "issued_is_reserved"
    assert await broken(issued_quantity=ONE) == "consumed_when_issued"
    assert await broken(source_id=uuid.uuid7()) == "source_is_whole"
    assert await broken(note=None) == "kept_for_something"


async def test_one_open_count_and_one_rule(stockroom: Stockroom, moved: Moved) -> None:
    def count(number: str) -> InventoryCount:
        return InventoryCount(**stockroom.ids(), number=number, warehouse_id=moved.warehouse_id)

    await stockroom.add(count("SYN-1"))
    second = await violated_constraint(stockroom.session, count("SYN-2"))
    assert second == "uq_inventory_counts_one_open"
    rule = {"product_id": moved.product_id, "warehouse_id": moved.warehouse_id}
    low = ReorderRule(**stockroom.ids(), **rule, minimum_quantity=Decimal(2), reorder_point=ONE)
    name = await violated_constraint(stockroom.session, low)
    assert name == "ck_reorder_rules_point_above_minimum"
