"""Records whose last day somebody is told of in advance (D-101)."""

from typing import Final

from sqlalchemy import SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

REMIND_DAYS_RANGE: Final = (0, 365)
REMIND_DAYS_DEFAULT: Final = 30


class RemindersMixin:
    """Declare `between("remind_days_before", REMIND_DAYS_RANGE)` beside it, and a column for each
    day that was last reminded of, which the audit policy ignores."""

    remind_days_before: Mapped[int] = mapped_column(
        SmallInteger, server_default=str(REMIND_DAYS_DEFAULT), sort_order=70
    )
