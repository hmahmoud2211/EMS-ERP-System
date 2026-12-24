"""The three-way match, and how a cost is shared (D-171)."""

import random
import uuid
from decimal import Decimal

import pytest

from app.modules.procurement.enums import MatchProblem
from app.modules.procurement.services.matching import (
    BilledCharge,
    BilledGoods,
    OrderFacts,
    Owed,
    Problem,
    Tolerances,
    match,
    shares,
)

LINE, OTHER = uuid.uuid7(), uuid.uuid7()


def order(received: str = "10", billed: str = "0", delivery_billed: str = "0") -> OrderFacts:
    """At 5 each, with a delivery of 20."""
    owed = Owed(Decimal(5), Decimal(received), Decimal(billed))
    lines = {LINE: owed, OTHER: Owed(Decimal(7), Decimal(1), Decimal(0))}
    return OrderFacts(lines, Decimal(20), Decimal(delivery_billed))


def goods(quantity: str, price: str = "5") -> BilledGoods:
    return BilledGoods(LINE, Decimal(quantity), Decimal(price))


def test_what_was_ordered_and_came_matches() -> None:
    delivery = BilledCharge("delivery", Decimal(20))
    assert match([goods("10")], [delivery], order(), Tolerances()) == []
    # Less than came, or cheaper, is no problem.
    assert match([goods("3", "4.5")], [], order(), Tolerances()) == []


@pytest.mark.parametrize(
    ("facts", "billed", "expected"),
    [(order(received="8"), "10", "8"), (order(billed="6"), "11", "10")],
)
def test_more_than_came_with_the_other_invoices(
    facts: OrderFacts, billed: str, expected: str
) -> None:
    line = goods("10") if billed == "10" else goods("5")
    [problem] = match([line], [], facts, Tolerances())
    assert problem == Problem(MatchProblem.QUANTITY, Decimal(billed), Decimal(expected), LINE)


def test_one_line_of_the_order_billed_twice_counts_together() -> None:
    found = match([goods("6"), goods("5", "5.5")], [], order(), Tolerances())
    assert [(each.problem, each.billed) for each in found] == [
        (MatchProblem.QUANTITY, Decimal(11)),
        (MatchProblem.PRICE, Decimal("5.5")),
    ]


def test_a_tolerance_holds_up_to_its_edge() -> None:
    allowed = Tolerances(quantity=Decimal(10), price=Decimal(2))
    assert match([goods("11", "5.1")], [], order(), allowed) == []
    found = match([goods("11.0001", "5.1001")], [], order(), allowed)
    assert [each.problem for each in found] == [MatchProblem.QUANTITY, MatchProblem.PRICE]
    # Nothing came, so no share of it is allowed.
    [problem] = match([goods("0.1")], [], order(received="0"), allowed)
    assert problem.problem is MatchProblem.QUANTITY


def test_charges() -> None:
    delivery = BilledCharge("delivery", Decimal(15))
    [over] = match([], [delivery], order(delivery_billed="6"), Tolerances())
    assert over == Problem(MatchProblem.DELIVERY, Decimal(21), Decimal(20))
    assert match([], [delivery], order(delivery_billed="6"), Tolerances(price=Decimal(5))) == []
    customs = [BilledCharge("customs", Decimal(3)), BilledCharge("insurance", Decimal(4))]
    [unordered] = match([], customs, order(), Tolerances(price=Decimal(100)))
    assert unordered == Problem(MatchProblem.CHARGE, Decimal(7), Decimal(0))


def test_without_an_order_nothing_matches() -> None:
    customs = [BilledCharge("customs", Decimal(3))]
    generous = Tolerances(Decimal(100), Decimal(100))
    assert match([], customs, None, generous) == [Problem(MatchProblem.NO_ORDER)]


@pytest.mark.parametrize("minor_units", [0, 2, 3])
def test_shares_add_up_to_the_whole(minor_units: int) -> None:
    chance = random.Random(minor_units)  # noqa: S311  # Synthetic numbers, the same every time.
    for _ in range(300):
        weights = [
            Decimal(chance.choice([0, chance.randint(1, 10**6)])).scaleb(-3)
            for _ in range(chance.randint(1, 12))
        ] + [Decimal(1)]
        total = Decimal(chance.randint(1, 10**7)).scaleb(-minor_units)
        spread = shares(total, weights, minor_units)
        assert sum(spread) == total
        assert all(share >= 0 for share in spread)
        # A cost never goes to what weighs nothing.
        assert all(share == 0 for share, each in zip(spread, weights, strict=True) if not each)
        assert all(share == round(share, minor_units) for share in spread)
