"""How a supplier's evaluations are summed up (D-166): the four scores weigh alike."""

from collections.abc import Mapping
from decimal import Decimal


def overall(averages: Mapping[str, Decimal]) -> str:
    return f"{sum(averages.values(), Decimal(0)) / len(averages):.1f}"
