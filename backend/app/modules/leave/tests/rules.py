"""Rules to count with in the unit tests (D-107). The numbers are nobody's policy."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any, Final

from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.rules import Rule, RuleBook, Step, rule_book
from app.modules.leave.years import LeaveYear

YEAR: Final = LeaveYear(date(2027, 1, 1))
BRANCH: Final = uuid.UUID(int=7)
LONG_AGO: Final = date(2020, 1, 1)


def rule(days: int | dict[int, int] = 24, **values: Any) -> Rule:
    """The organization's, from long ago and for good: that many days a year, given monthly.
    `days` may be steps: months of service to days."""
    steps = days if isinstance(days, dict) else {0: days}
    defaults: dict[str, Any] = {
        "policy_id": uuid.uuid7(),
        "branch_id": None,
        "starts_on": LONG_AGO,
        "ends_on": None,
        "accrual": LeaveAccrual.MONTHLY,
        "steps": tuple(Step(months, Decimal(each)) for months, each in steps.items()),
    }
    return Rule(**(defaults | values))


def book(*rules: Rule) -> RuleBook:
    return rule_book(rules, BRANCH)
