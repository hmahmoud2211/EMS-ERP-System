"""Converting lines to the base currency, as plain arithmetic (ACCOUNTING_RULES §7, §9)."""

from decimal import Decimal

import pytest

from app.modules.finance.services.conversion import fits, rounded, to_base

RATES = {"EGP": Decimal(1), "USD": Decimal("50.125"), "KWD": Decimal("163.33333333")}


def _converted(*lines: tuple[str, str], minor_units: int = 2) -> list[str]:
    amounts = [(Decimal(amount), currency) for amount, currency in lines]
    return [str(amount) for amount in to_base(amounts, RATES, minor_units)]


@pytest.mark.parametrize(
    ("amount", "minor_units", "expected"),
    [
        ("0.005", 2, "0.01"),  # Half up, not to the even neighbour.
        ("0.015", 2, "0.02"),
        ("0.0049", 2, "0.00"),
        ("-0.005", 2, "-0.01"),
        ("1.2345", 3, "1.235"),
        ("2.5", 0, "3"),
        ("123456789012345.6789", 4, "123456789012345.6789"),
    ],
)
def test_rounds_half_up_to_the_minor_units(amount: str, minor_units: int, expected: str) -> None:
    assert str(rounded(Decimal(amount), minor_units)) == expected


def test_an_amount_fits_a_currency_with_enough_decimals() -> None:
    assert fits(Decimal("1.50"), 2)
    assert fits(Decimal("1.5000"), 1)
    assert not fits(Decimal("1.505"), 2)
    assert not fits(Decimal("0.5"), 0)


def test_the_base_currency_stays_as_it_is() -> None:
    assert _converted(("100.10", "EGP"), ("-100.10", "EGP")) == ["100.10", "-100.10"]


def test_each_line_is_rounded_on_its_own() -> None:
    assert _converted(("1.01", "USD"), ("2.02", "EGP")) == ["50.63", "2.02"]


def test_what_rounding_leaves_over_goes_to_the_last_line_of_its_currency() -> None:
    """1.01 is 50.62625, rounded up each time: the three make 151.89, but 3.03 is 151.87875."""
    lines = [("1.01", "USD"), ("1.01", "USD"), ("1.01", "USD"), ("-3.03", "USD")]
    assert _converted(*lines) == ["50.63", "50.63", "50.63", "-151.89"]
    # The other way round, one of the small lines takes it.
    flipped = [("3.03", "USD"), ("-1.01", "USD"), ("-1.01", "USD"), ("-1.01", "USD")]
    assert _converted(*flipped) == ["151.88", "-50.63", "-50.63", "-50.62"]


def test_a_line_never_changes_sides_to_take_it() -> None:
    """The last line is too small for what is left over, so the one before it takes it."""
    amounts = ("-0.13", "0.04", "0.04", "0.04", "0.01")
    lines = [(Decimal(amount), "XXX") for amount in amounts]
    converted = to_base(lines, {"XXX": Decimal("0.4")}, 2)
    expected = ("-0.05", "0.02", "0.02", "0.01", "0.00")
    assert converted == [Decimal(amount) for amount in expected]


def test_each_currency_settles_on_its_own() -> None:
    lines = [("3.03", "USD"), ("7.00", "EGP"), ("-1.01", "USD"), ("-2.02", "USD"), ("-7.00", "EGP")]
    converted = _converted(*lines)
    assert converted == ["151.88", "7.00", "-50.63", "-101.25", "-7.00"]
    assert sum(Decimal(amount) for amount in converted) == 0


def test_lines_that_do_not_balance_are_left_alone() -> None:
    """Whoever posts is told so. Nothing is made up to hide it."""
    assert _converted(("1.01", "USD"), ("-1.00", "USD")) == ["50.63", "-50.13"]
    assert _converted(("10.00", "USD"), ("-501.26", "EGP")) == ["501.25", "-501.26"]


def test_large_amounts_lose_nothing() -> None:
    assert _converted(("999999999999.999", "KWD"), minor_units=4) == ["163333333329999.8367"]
