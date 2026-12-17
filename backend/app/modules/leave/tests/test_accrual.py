"""How many days a leave year gives, and when (D-107). The numbers are nobody's policy."""

import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.modules.leave.accrual import Service, accruals
from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.tests.rules import BRANCH, LONG_AGO, YEAR, book, rule

D = Decimal
HERE_FOR_LONG = Service(LONG_AGO)


def test_monthly_days_come_as_each_month_ends() -> None:
    given = accruals(book(rule(24)), HERE_FOR_LONG, YEAR)
    assert list(given) == [last for _, last in YEAR.months()]
    assert set(given.values()) == {D(2)}


@pytest.mark.parametrize("days", [21, 25, 30, 7])
def test_twelve_months_always_come_to_the_whole_year(days: int) -> None:
    """Rounding each month alone would lose some: 25 / 12 is 2.0833."""
    given = accruals(book(rule(days)), HERE_FOR_LONG, YEAR)
    assert sum(given.values()) == days
    assert max(given.values()) - min(given.values()) <= D("0.01")


def test_yearly_days_come_at_once() -> None:
    yearly = rule(21, accrual=LeaveAccrual.YEARLY)
    assert accruals(book(yearly), HERE_FOR_LONG, YEAR) == {date(2027, 1, 1): D(21)}


def test_who_joins_in_the_year_gets_the_days_that_are_left_of_it() -> None:
    """From 16 June: half of June, and six months."""
    joined = Service(date(2027, 6, 16))
    yearly = accruals(book(rule(24, accrual=LeaveAccrual.YEARLY)), joined, YEAR)
    assert yearly == {date(2027, 6, 16): D(13)}
    monthly = accruals(book(rule(24)), joined, YEAR)
    assert monthly[date(2027, 6, 30)] == D(1)
    assert sum(monthly.values()) == D(13)


def test_who_leaves_gets_days_to_the_last_one_worked() -> None:
    leaver = Service(LONG_AGO, left_on=date(2027, 3, 15))
    monthly = accruals(book(rule(31 * 12)), leaver, YEAR)
    assert monthly == {
        date(2027, 1, 31): D(31),
        date(2027, 2, 28): D(31),
        date(2027, 3, 15): D(15),
    }
    yearly = accruals(book(rule(24, accrual=LeaveAccrual.YEARLY)), leaver, YEAR)
    assert yearly == {date(2027, 1, 1): D("4.97")}


def test_nobody_gets_days_outside_their_service() -> None:
    assert accruals(book(rule(24)), Service(date(2028, 1, 1)), YEAR) == {}
    assert accruals(book(rule(24)), Service(LONG_AGO, date(2026, 12, 31)), YEAR) == {}


def test_longer_service_gives_more_from_the_month_it_is_reached_in() -> None:
    """Twelve months of service on 10 April, so April is worth the higher step already."""
    stepped = rule({0: 12, 12: 24})
    given = accruals(book(stepped), Service(date(2026, 4, 10)), YEAR)
    assert given[date(2027, 3, 31)] == D(1)
    assert given[date(2027, 4, 30)] == D(2)
    yearly = rule({0: 12, 12: 24}, accrual=LeaveAccrual.YEARLY)
    assert accruals(book(yearly), Service(date(2026, 4, 10)), YEAR) == {date(2027, 1, 1): D(21)}


def test_the_rule_in_force_at_the_end_of_a_month_decides_it() -> None:
    old = rule(12, ends_on=date(2027, 6, 14))
    new = rule(24, starts_on=date(2027, 6, 15))
    given = accruals(book(old, new), HERE_FOR_LONG, YEAR)
    assert given[date(2027, 5, 31)] == D(1)
    assert given[date(2027, 6, 30)] == D(2)


def test_yearly_days_of_a_new_rule_come_as_it_starts() -> None:
    old = rule(12, accrual=LeaveAccrual.YEARLY, ends_on=date(2027, 6, 30))
    new = rule(24, accrual=LeaveAccrual.YEARLY, starts_on=date(2027, 7, 1))
    given = accruals(book(old, new), HERE_FOR_LONG, YEAR)
    assert given == {date(2027, 1, 1): D(6), date(2027, 7, 1): D(12)}


def test_without_a_rule_nothing_is_given() -> None:
    begun = rule(12, starts_on=date(2027, 11, 1))
    assert list(accruals(book(begun), HERE_FOR_LONG, YEAR)) == [
        date(2027, 11, 30),
        date(2027, 12, 31),
    ]
    assert accruals(book(), HERE_FOR_LONG, YEAR) == {}
    assert accruals(book(rule(0)), HERE_FOR_LONG, YEAR) == {}


def test_a_branch_has_its_own_rule_first() -> None:
    own = rule(36, branch_id=BRANCH, ends_on=date(2027, 1, 31))
    given = accruals(book(rule(24), own), HERE_FOR_LONG, YEAR)
    assert (given[date(2027, 1, 31)], given[date(2027, 2, 28)]) == (D(3), D(2))
    others = rule(36, branch_id=uuid.UUID(int=8))
    assert book(rule(24), others).rules[0].branch_id is None
    assert len(book(rule(24), others).rules) == 1
