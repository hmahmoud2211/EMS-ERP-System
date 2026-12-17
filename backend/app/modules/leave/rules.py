"""Which rules govern somebody's leave of a type on a day (D-107), with no database of its own.

A policy is in force from one day to another. One of the employee's own branch comes before the
organization's. Without either, nothing is given, and nothing says what may be asked for.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.modules.leave.enums import LeaveAccrual


@dataclass(frozen=True, slots=True)
class Step:
    """How many days a year somebody has from so many months of service on."""

    after_months: int
    days: Decimal


@dataclass(frozen=True, slots=True)
class Rule:
    """What a policy says."""

    policy_id: uuid.UUID
    # None: the organization's, for every branch without its own.
    branch_id: uuid.UUID | None
    starts_on: date
    ends_on: date | None
    # None for a type without a balance, which has no steps either.
    accrual: LeaveAccrual | None = None
    # In order of service.
    steps: tuple[Step, ...] = ()
    carryover_max_days: Decimal | None = None
    carryover_expires_after_months: int | None = None
    notice_days: int = 0
    backdated_days: int = 0
    max_days_per_request: Decimal | None = None
    available_after_months: int = 0
    document_after_days: int | None = None

    def covers(self, on: date) -> bool:
        return self.starts_on <= on and (self.ends_on is None or on <= self.ends_on)

    def days_a_year(self, served_months: int) -> Decimal:
        reached = [step.days for step in self.steps if step.after_months <= served_months]
        return reached[-1] if reached else Decimal(0)


@dataclass(frozen=True, slots=True)
class RuleBook:
    """The rules of one type that may govern one employee: their branch's, then the
    organization's."""

    rules: tuple[Rule, ...] = ()

    def on(self, day: date) -> Rule | None:
        return next((rule for rule in self.rules if rule.covers(day)), None)


def rule_book(rules: Iterable[Rule], branch_id: uuid.UUID) -> RuleBook:
    """Of somebody who works in the branch. The database keeps two policies of one branch from
    covering the same day."""
    own = [rule for rule in rules if rule.branch_id in (None, branch_id)]
    return RuleBook(tuple(sorted(own, key=lambda rule: (rule.branch_id is None, rule.starts_on))))
