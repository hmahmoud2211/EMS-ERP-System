"""Database rules of the stock tables (DATABASE_SCHEMA §20, D-162)."""

import uuid
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.modules.inventory.models import (
    ProductCost,
    StockMove,
    StockOperation,
    StockQuant,
    StockRevaluation,
)
from app.modules.inventory.services.revaluing import AddedCost, StockCosts
from app.modules.inventory.services.sources import Source
from app.modules.inventory.tests.stocked import Moved, move_stock
from app.modules.inventory.tests.support import Stockroom
from tests.support.constraints import violated_constraint

ONE = Decimal(1)


@pytest.fixture
async def moved(stockroom: Stockroom) -> Moved:
    return await move_stock(stockroom)


@pytest.mark.parametrize("table", ["stock_moves", "stock_operations"])
@pytest.mark.parametrize(
    "statement",
    ["UPDATE {} SET updated_at = now()", "DELETE FROM {}", "TRUNCATE {} CASCADE"],
)
async def test_the_ledger_is_only_added_to(
    stockroom: Stockroom, moved: Moved, table: str, statement: str
) -> None:
    with pytest.raises(DBAPIError):
        async with stockroom.session.begin_nested():
            await stockroom.session.execute(text(statement.format(table)))


async def test_nor_are_costs_that_came_later_changed(stockroom: Stockroom, moved: Moved) -> None:
    source = Source("synthetic.record", uuid.uuid7())
    costs = StockCosts(stockroom.session, stockroom.organization_id)
    # Six of the ten are left to carry their part.
    added = await costs.add([AddedCost(moved.product_id, Decimal(10), Decimal(5))], source)
    assert added == [Decimal(3)]
    await costs.take_back(source)
    twice = StockRevaluation(
        **stockroom.ids(),
        product_id=moved.product_id,
        quantity=0,
        value=ONE,
        variance=0,
        currency_code="EGP",
        source_type=source.type,
        source_id=source.id,
    )
    name = await violated_constraint(stockroom.session, twice)
    assert name == "ck_stock_revaluations_nothing_carries_nothing"
    for statement in ("UPDATE {} SET updated_at = now()", "DELETE FROM {}", "TRUNCATE {} CASCADE"):
        with pytest.raises(DBAPIError):
            async with stockroom.session.begin_nested():
                await stockroom.session.execute(text(statement.format("stock_revaluations")))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"quantity": Decimal(0)}, "ck_stock_moves_quantity_positive"),
        ({"value": Decimal(-1)}, "ck_stock_moves_cost_never_negative"),
        ({"position": 0}, "ck_stock_moves_position_positive"),
        ({"position": 1}, "uq_stock_moves_operation_id_position"),
        ({"kind": "gift", "to_location_id": None}, "ck_stock_moves_kind"),
        ({"to_location_id": None}, "ck_stock_moves_arrives"),
        ({"from_location_id": "other"}, "ck_stock_moves_leaves"),
        ({"kind": "transfer", "from_location_id": "bin"}, "ck_stock_moves_goes_somewhere"),
        ({"kind": "return"}, "ck_stock_moves_returns_an_issue"),
        ({"kind": "adjustment", "from_location_id": "other"}, "ck_stock_moves_adjusts_one_end"),
        ({"kind": "adjustment", "to_location_id": None}, "ck_stock_moves_adjusts_one_end"),
        ({"reservation_id": uuid.uuid7()}, "ck_stock_moves_reserved_for_an_issue"),
        ({"serial_id": "serial", "quantity": Decimal(2)}, "ck_stock_moves_serial_is_one"),
        ({"to_location_id": uuid.uuid7()}, "fk_stock_moves_to_location"),
    ],
)
async def test_move_rules(
    stockroom: Stockroom, moved: Moved, values: dict[str, Any], constraint: str
) -> None:
    named = {"bin": moved.bin_id, "other": moved.other_bin_id, "serial": moved.serial_id}
    values = {key: named.get(value, value) if isinstance(value, str) else value
              for key, value in values.items()}  # fmt: skip
    defaults = {
        "operation_id": moved.issue_id,
        "position": 9,
        "kind": "receipt",
        "product_id": moved.product_id,
        "to_location_id": moved.bin_id,
        "quantity": ONE,
        "unit_cost": ONE,
        "value": ONE,
        "currency_code": "EGP",
    }
    record = StockMove(**stockroom.ids(), **(defaults | values))
    broken = await violated_constraint(stockroom.session, record)
    assert broken == constraint


async def test_quant_rules(stockroom: Stockroom, moved: Moved) -> None:
    async def broken(**values: Any) -> str:
        defaults = {"product_id": moved.product_id, "location_id": moved.other_bin_id}
        record = StockQuant(**stockroom.ids(), **(defaults | {"quantity": ONE} | values))
        return await violated_constraint(stockroom.session, record)

    assert await broken(quantity=Decimal(-1)) == "ck_stock_quants_never_negative"
    limit = {"quantity": Decimal(-2), "negative_limit": ONE}
    assert await broken(**limit) == "ck_stock_quants_never_negative"
    assert await broken(reserved_quantity=Decimal(2)) == "ck_stock_quants_reserved_is_there"
    assert await broken(location_id=moved.bin_id) == "uq_stock_quants_place"
    numbered = {"serial_id": moved.serial_id}
    assert await broken(**numbered, quantity=Decimal(2)) == "ck_stock_quants_serial_is_one"
    assert await broken(**numbered) == "uq_stock_quants_serial_in_one_place"


async def test_cost_rules(stockroom: Stockroom) -> None:
    async def broken(**values: Any) -> str:
        defaults = {"product_id": await stockroom.product(), "currency_code": "EGP"}
        record = ProductCost(**stockroom.ids(), **(defaults | values))
        return await violated_constraint(stockroom.session, record)

    worth = "ck_product_costs_value_goes_with_quantity"
    assert await broken(quantity=-ONE, value=ONE) == worth
    assert await broken(quantity=ONE, value=-ONE) == worth
    assert await broken(value=ONE) == worth


async def test_only_a_transfer_has_two_ends(stockroom: Stockroom, moved: Moved) -> None:
    for kind, to in (("transfer", None), ("issue", moved.warehouse_id)):
        record = StockOperation(
            **stockroom.ids(),
            number=f"SYN-{kind}",
            kind=kind,
            warehouse_id=moved.warehouse_id,
            to_warehouse_id=to,
        )
        name = await violated_constraint(stockroom.session, record)
        assert name == "ck_stock_operations_transfer_has_two_ends"


async def test_what_goes_back_to_a_supplier_says_what_for(
    stockroom: Stockroom, moved: Moved
) -> None:
    for kind, source, name in (
        ("supplier_return", {}, "goes_back_for_something"),
        ("receipt", {"source_type": "synthetic.record"}, "source_whole"),
    ):
        record = StockOperation(
            **stockroom.ids(),
            **source,
            number=f"SYN-{kind}",
            kind=kind,
            warehouse_id=moved.warehouse_id,
        )
        violated = await violated_constraint(stockroom.session, record)
        assert violated == f"ck_stock_operations_{name}"
