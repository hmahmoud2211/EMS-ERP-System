"""How many days a leave year gives somebody, and on which days (D-107).

Each month is worth a twelfth of what their service gives for a year, by the rule in force on its
last day, and for the part of it they are employed. Days that are given yearly all come at once:
as the year begins, as the employee joins, or as the rule starts, whichever is last.

What has been given is rounded to the hundredth as a whole, never month by month, so twelve months
of 21 days a year come to 21.
"""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction
from math import floor
from typing import Final

from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.rules import RuleBook
from app.modules.leave.years import MONTHS, LeaveYear, months_served

_HUNDREDTHS: Final = 100


@dataclass(frozen=True, slots=True)
class Service:
    """From when, and to which last day, somebody works for the organization."""

    joined_on: date
    left_on: date | None = None

    def days_in(self, first: date, last: date) -> int:
        """How many days of a period they are employed on."""
        start = max(first, self.joined_on)
        end = last if self.left_on is None else min(last, self.left_on)
        return max(0, (end - start).days + 1)


def accruals(book: RuleBook, service: Service, year: LeaveYear) -> dict[date, Decimal]:
    """What the leave year gives, by the day it is given."""
    given: dict[date, Fraction] = defaultdict(Fraction)
    for first, last in year.months():
        employed = service.days_in(first, last)
        if not employed:
            continue
        due = last if service.left_on is None else min(last, service.left_on)
        rule = book.on(due)
        if rule is None or rule.accrual is None:
            continue
        share = Fraction(employed, (last - first).days + 1)
        days_a_year = rule.days_a_year(months_served(service.joined_on, due))
        is_yearly = rule.accrual is LeaveAccrual.YEARLY
        on = max(year.start, service.joined_on, rule.starts_on) if is_yearly else due
        given[on] += Fraction(days_a_year) / MONTHS * share
    return _rounded(given)


def _rounded(given: Mapping[date, Fraction]) -> dict[date, Decimal]:
    total, so_far = Fraction(), Decimal(0)
    rounded: dict[date, Decimal] = {}
    for on in sorted(given):
        total += given[on]
        whole = Decimal(floor(total * _HUNDREDTHS + Fraction(1, 2))) / _HUNDREDTHS
        if whole != so_far:
            rounded[on] = whole - so_far
        so_far = whole
    return rounded
