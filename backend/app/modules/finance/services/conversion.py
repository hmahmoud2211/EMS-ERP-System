"""Converting an entry's lines to the base currency (ACCOUNTING_RULES §7, §9; D-095).

Pure functions on signed amounts: positive is a debit, negative a credit. Every line is rounded on
its own, half up. Where the lines of a currency balance, their converted amounts must too, so what
rounding leaves over goes to the last of them that can take it and stay on its side.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Context, Decimal
from typing import Final

ZERO: Final = Decimal(0)
# More digits than an amount of 19 times a rate of 18 can need.
_EXACT: Final = Context(prec=50, rounding=ROUND_HALF_UP)

type Amount = tuple[Decimal, str]


def rounded(amount: Decimal, minor_units: int) -> Decimal:
    return amount.quantize(Decimal(1).scaleb(-minor_units), context=_EXACT)


def fits(amount: Decimal, minor_units: int) -> bool:
    """Whether the amount has no more decimals than its currency."""
    return rounded(amount, minor_units) == amount


def to_base(
    lines: Sequence[Amount], rates: Mapping[str, Decimal], minor_units: int
) -> list[Decimal]:
    """Each `(amount, currency)` in the base currency, whose own rate is 1."""
    converted = [
        rounded(_EXACT.multiply(amount, rates[currency]), minor_units) for amount, currency in lines
    ]
    for indexes in _of_each_currency(lines).values():
        if sum((lines[index][0] for index in indexes), ZERO) == 0:
            _settle(converted, lines, indexes)
    return converted


def _of_each_currency(lines: Sequence[Amount]) -> dict[str, list[int]]:
    grouped = defaultdict(list)
    for index, (_, currency) in enumerate(lines):
        grouped[currency].append(index)
    return grouped


def _settle(converted: list[Decimal], lines: Sequence[Amount], indexes: Sequence[int]) -> None:
    """Takes what is left over from one line. The side that came out smaller always can give it."""
    left_over = sum((converted[index] for index in indexes), ZERO)
    if left_over == 0:
        return
    for index in reversed(indexes):
        settled = converted[index] - left_over
        if settled * lines[index][0] >= 0:
            converted[index] = settled
            return
