"""How somebody's balance of a leave type goes (D-107), with no database of its own.

The ledger holds what happened. From there on this works out what the rules give, what they let
lapse, and so what is left on any day to come, with whatever leave is still to be decided.

A leave year begins with what the last one left, up to the rule's carryover: the rest expires on
its first day. What was carried lapses some months into the year, if the rule says so, as far as
leave hasn't used it. Leave uses what was carried first. On one day, what expires goes before what
is given, and that before what is taken, so a leave from the day carried days lapse can't use them.

Once somebody has left, nothing expires any more: their settlement is payroll's.
"""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Final

from app.modules.leave.accrual import Service, accruals
from app.modules.leave.rules import RuleBook
from app.modules.leave.years import ONE_DAY, LeaveYear, add_months, year_of, years_between

NOTHING: Final = Decimal(0)

type ByDay = Mapping[date, Decimal]


@dataclass(slots=True)
class Course:
    """Where a balance went."""

    balance: Decimal
    # What the rules gave and let expire, by day. Expiries are negative.
    accrued: dict[date, Decimal] = field(default_factory=dict)
    expired: dict[date, Decimal] = field(default_factory=dict)
    # What was left after the leave that begins on a day.
    after_leave: dict[date, Decimal] = field(default_factory=dict)
    # What is left of what the current leave year began with.
    carried: Decimal = NOTHING

    def expire(self, on: date, days: Decimal) -> None:
        """Never more than is left."""
        days = min(days, self.balance)
        if days > NOTHING:
            self.expired[on] = -days
            self.balance -= days

    def lowest_from(self, day: date) -> Decimal:
        """What is left after the leave that begins that day, or after any later one."""
        return min((left for on, left in self.after_leave.items() if on >= day), default=NOTHING)


@dataclass(frozen=True, slots=True)
class Account:
    """One employee's days of one type, from the first leave year the rules still count."""

    book: RuleBook
    service: Service
    first_year: LeaveYear
    # What the ledger comes to before that year.
    opening: Decimal = NOTHING
    # What it holds from then on: leave, with a minus, by the day it begins, and adjustments.
    taken: ByDay = field(default_factory=dict)
    adjusted: ByDay = field(default_factory=dict)

    def course(self, until: date, asked: ByDay | None = None) -> Course:
        """To the end of the day. `asked` is leave that the ledger doesn't have."""
        taken = dict(self.taken)
        course = Course(self.opening)
        for on, days in sorted((asked or {}).items()):
            if on < self.first_year.start:
                course.balance += days
                course.after_leave[on] = course.balance
            else:
                taken[on] = taken.get(on, NOTHING) + days
        years = years_between(self.first_year, year_of(until, self.first_year.start.month))
        given = {on: days for year in years for on, days in self._accruals(year)}
        lapses = {lapse for year in years if (lapse := self._lapses_on(year)) is not None}
        starts = {year.start for year in years}
        for on in sorted({*starts, *lapses, *given, *self.adjusted, *taken}):
            if on > until:
                break
            if self.service.left_on is None or on <= self.service.left_on:
                if on in starts:
                    self._carry_over(course, on)
                elif on in lapses:
                    course.expire(on, course.carried)
                    course.carried = NOTHING
            if on in given:
                course.accrued[on] = given[on]
            course.balance += given.get(on, NOTHING) + self.adjusted.get(on, NOTHING)
            if on in taken:
                course.balance += taken[on]
                course.carried = max(NOTHING, course.carried + taken[on])
                course.after_leave[on] = course.balance
        return course

    def _accruals(self, year: LeaveYear) -> Iterator[tuple[date, Decimal]]:
        yield from accruals(self.book, self.service, year).items()

    def _carry_over(self, course: Course, on: date) -> None:
        """By the rule in force on the last day of the old year. Without one, all of it stays."""
        rule = self.book.on(on - ONE_DAY)
        if rule is not None and rule.carryover_max_days is not None:
            course.expire(on, course.balance - rule.carryover_max_days)
        course.carried = max(NOTHING, course.balance)

    def _lapses_on(self, year: LeaveYear) -> date | None:
        """The first day on which what the year began with can no longer be used."""
        rule = self.book.on(year.start - ONE_DAY)
        months = rule.carryover_expires_after_months if rule is not None else None
        return add_months(year.start, months) if months is not None else None
