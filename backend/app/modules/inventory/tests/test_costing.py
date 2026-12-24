"""The weighted average cost (Q-002, D-162)."""

import random
import uuid
from decimal import Decimal

import pytest

from app.modules.inventory.models import ProductCost
from app.modules.inventory.services import costing
from app.shared.services.rounding import rounded


def nothing() -> ProductCost:
    zero = Decimal(0)
    return ProductCost(product_id=uuid.uuid7(), quantity=zero, value=zero, average_cost=None)


def test_what_comes_in_moves_the_average_and_what_goes_out_does_not() -> None:
    cost = nothing()
    costing.add(cost, Decimal(10), Decimal(100), 2)
    costing.add(cost, Decimal(30), Decimal(600), 2)
    assert cost.average_cost == Decimal("17.5")  # 700 / 40, and not the middle of 10 and 20.
    assert costing.take(cost, Decimal(4), 2) == Decimal(70)
    assert (cost.quantity, cost.value, cost.average_cost) == (
        Decimal(36),
        Decimal(630),
        Decimal("17.5"),
    )


def test_the_last_one_takes_what_is_left() -> None:
    cost = nothing()
    costing.add(cost, Decimal(3), Decimal(100), 2)
    worth = [costing.take(cost, Decimal(1), 2) for _ in range(3)]
    assert worth == [Decimal("33.33"), Decimal("33.34"), Decimal("33.33")]
    assert cost.quantity == cost.value == 0
    assert cost.average_cost == Decimal("33.3333")  # For the next receipt that states none.


def test_a_cost_that_comes_later_moves_the_average_alone() -> None:
    cost = nothing()
    costing.add(cost, Decimal(8), Decimal(80), 2)
    costing.revalue(cost, Decimal(10))
    assert (cost.quantity, cost.value, cost.average_cost) == tuple(
        Decimal(each) for each in ("8", "90", "11.25")
    )
    costing.revalue(cost, Decimal(-10))
    assert (cost.value, cost.average_cost) == (Decimal(80), Decimal(10))


@pytest.mark.parametrize("minor_units", [0, 2, 3])
def test_no_value_is_made_or_lost(minor_units: int) -> None:
    chance = random.Random(minor_units)  # noqa: S311  # Synthetic numbers, the same every time.
    cost, balance = nothing(), Decimal(0)
    for _ in range(500):
        if cost.quantity == 0 or chance.random() < 0.4:
            quantity = Decimal(chance.randint(1, 90000)).scaleb(-3)
            value = rounded(quantity * chance.randint(0, 999), minor_units)
            costing.add(cost, quantity, value, minor_units)
            balance += value
        else:
            part = Decimal(chance.randint(1, int(cost.quantity * 1000))).scaleb(-3)
            value = costing.take(cost, part, minor_units)
            assert value >= 0
            balance -= value
        assert cost.value == balance >= 0
        assert cost.quantity > 0 or cost.value == 0


def test_what_comes_in_covers_what_went_out_before_it() -> None:
    cost = nothing()
    costing.add(cost, Decimal(2), Decimal(20), 2)
    assert costing.take(cost, Decimal(5), 2) == Decimal(50)  # Three of them below zero, at 10.
    assert (cost.quantity, cost.value) == (Decimal(-3), Decimal(-30))
    assert costing.add(cost, Decimal(1), Decimal(12), 2) == Decimal(2)
    assert (cost.quantity, cost.value) == (Decimal(-2), Decimal(-20))
    assert costing.add(cost, Decimal(4), Decimal(48), 2) == Decimal(4)
    # What is left cost 12, and nothing of what went out.
    assert (cost.quantity, cost.value, cost.average_cost) == (Decimal(2), Decimal(24), Decimal(12))


@pytest.mark.parametrize("minor_units", [0, 2, 3])
def test_no_value_is_made_or_lost_below_zero(minor_units: int) -> None:
    chance = random.Random(minor_units)  # noqa: S311  # Synthetic numbers, the same every time.
    cost, balance = nothing(), Decimal(0)
    for turn in range(500):
        quantity = Decimal(chance.randint(1, 90000)).scaleb(-3)
        if turn == 0 or chance.random() < 0.5:
            value = rounded(quantity * chance.randint(0, 999), minor_units)
            balance += value - costing.add(cost, quantity, value, minor_units)
        else:
            value = costing.take(cost, quantity, minor_units)
            assert value >= 0
            balance -= value
        assert cost.value == balance
        assert cost.value * cost.quantity >= 0
        assert cost.quantity != 0 or cost.value == 0
