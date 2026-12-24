"""Comparing quotations (D-168): in one currency, and never a lowest that isn't known."""

import uuid
from decimal import Decimal

from app.modules.procurement.services.comparison import Offer, compare

CABLE, TRAY = uuid.uuid7(), uuid.uuid7()
QUANTITIES = {CABLE: Decimal(10), TRAY: Decimal(2)}
EGP = {"EGP": Decimal(1)}


def _offer(
    cable: str | None, tray: str | None, currency: str = "EGP", delivery: str = "0"
) -> Offer:
    prices = {CABLE: cable, TRAY: tray}
    return Offer(
        id=uuid.uuid7(),
        currency=currency,
        delivery_cost=Decimal(delivery),
        unit_prices={line: Decimal(price) for line, price in prices.items() if price is not None},
    )


def test_the_delivery_counts_towards_the_total_and_not_towards_a_line() -> None:
    cheap_lines, cheap_total = _offer("9", "5", delivery="50"), _offer("10", "5")
    result = compare([cheap_lines, cheap_total], QUANTITIES, EGP)
    assert result[cheap_lines.id].total == Decimal(150)
    assert result[cheap_total.id].total == Decimal(110)
    assert not result[cheap_lines.id].is_lowest
    assert result[cheap_total.id].is_lowest
    # They ask the same for a tray.
    assert result[cheap_lines.id].lowest_lines == {CABLE, TRAY}
    assert result[cheap_total.id].lowest_lines == {TRAY}


def test_one_that_leaves_a_line_out_is_never_the_lowest_total() -> None:
    partial, complete = _offer("1", None), _offer("10", "5")
    result = compare([partial, complete], QUANTITIES, EGP)
    assert (result[partial.id].is_complete, result[partial.id].is_lowest) == (False, False)
    assert result[partial.id].lowest_lines == {CABLE}
    assert result[complete.id].is_lowest


def test_compares_in_one_currency() -> None:
    dollars, pounds = _offer("1", "1", "USD"), _offer("49", "49")
    result = compare([dollars, pounds], QUANTITIES, EGP | {"USD": Decimal("50")})
    assert result[dollars.id].total == Decimal(600)
    assert result[dollars.id].amounts == {CABLE: Decimal(500), TRAY: Decimal(100)}
    assert result[pounds.id].is_lowest


def test_names_no_lowest_while_a_rate_is_missing() -> None:
    dollars, pounds = _offer("1", "1", "USD"), _offer("49", None)
    also = _offer("60", "60")
    result = compare([dollars, pounds, also], QUANTITIES, EGP)
    assert result[dollars.id].total is None
    assert result[dollars.id].amounts == {CABLE: None, TRAY: None}
    assert not any(each.is_lowest or each.lowest_lines for each in result.values())


def test_nothing_quoted_yet() -> None:
    assert compare([], QUANTITIES, {}) == {}
