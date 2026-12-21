"""Plain arithmetic over dates that modules share: leave years (D-107), and warranties (D-130)."""

from calendar import monthrange
from datetime import date
from typing import Final

MONTHS: Final = 12


def add_months(on: date, months: int) -> date:
    """The same day of another month, or its last one where it is shorter."""
    index = on.year * MONTHS + on.month - 1 + months
    year, month = index // MONTHS, index % MONTHS + 1
    return date(year, month, min(on.day, monthrange(year, month)[1]))
