"""What a revision comes to (D-126, ACCOUNTING_RULES §9): no database, `Decimal` only."""

from decimal import Decimal

import pytest

from app.modules.sales.services.totals import LineFigures, Terms, line_figures, totals
from app.shared.services.rounding import rounded

NO_TERMS = Terms(None, None, None)


def figures(*amounts: tuple[str, str | None]) -> list[LineFigures]:
    return [
        LineFigures(Decimal(amount), None if cost is None else Decimal(cost))
        for amount, cost in amounts
    ]


@pytest.mark.parametrize(
    ("value", "minor_units", "expected"),
    [("1.005", 2, "1.01"), ("1.004", 2, "1.00"), ("2.5", 0, "3"), ("-1.005", 2, "-1.01")],
)
def test_rounds_half_up_to_the_currencys_minor_units(
    value: str, minor_units: int, expected: str
) -> None:
    assert rounded(Decimal(value), minor_units) == Decimal(expected)


def test_each_line_is_rounded_before_the_lines_are_added() -> None:
    line = line_figures(Decimal("3"), Decimal("0.335"), Decimal("0.2"), 2)
    assert line == LineFigures(Decimal("1.01"), Decimal("0.60"))
    # Three such lines come to three rounded amounts, not to the rounded sum of 3.015.
    assert totals([line] * 3, NO_TERMS, 2).subtotal == Decimal("3.03")


def test_a_line_without_a_cost_has_none() -> None:
    assert line_figures(Decimal(2), Decimal(10), None, 2).cost_amount is None


def test_a_percentage_discount_and_the_tax_on_what_is_left() -> None:
    result = totals(
        figures(("1000.00", "600.00"), ("333.33", "100.00")),
        Terms(Decimal("10"), None, Decimal("14")),
        2,
    )
    assert result.subtotal == Decimal("1333.33")
    assert result.discount_total == Decimal("133.33")
    assert result.net == Decimal("1200.00")
    assert result.tax_total == Decimal("168.00")
    assert result.total == Decimal("1368.00")
    assert result.cost_total == Decimal("700.00")
    assert result.margin == Decimal("500.00")
    assert result.margin_percent == Decimal("41.67")
    assert result.discount_share == Decimal("10.00")


def test_an_amount_discount_is_rounded_like_any_amount() -> None:
    result = totals(figures(("100.00", "50.00")), Terms(None, Decimal("10.005"), None), 2)
    assert result.discount_total == Decimal("10.01")
    assert result.total == Decimal("89.99")


def test_the_margin_leaves_out_lines_without_a_cost() -> None:
    result = totals(figures(("100.00", "40.00"), ("50.00", None)), NO_TERMS, 2)
    assert (result.cost_total, result.uncosted) == (Decimal("40.00"), 1)
    assert result.margin == Decimal("110.00")


def test_a_discount_above_the_subtotal_is_told_and_taxes_nothing() -> None:
    result = totals(figures(("100.00", "40.00")), Terms(None, Decimal("150"), Decimal(14)), 2)
    assert result.discount_exceeds
    assert result.tax_total == Decimal(0)


def test_nothing_offered_has_no_percentages() -> None:
    result = totals([], NO_TERMS, 2)
    assert (result.subtotal, result.total, result.uncosted) == (Decimal(0), Decimal(0), 0)
    assert result.margin_percent is None
    assert result.discount_share is None
