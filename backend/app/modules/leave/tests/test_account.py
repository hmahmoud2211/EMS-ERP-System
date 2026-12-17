"""How a balance goes from day to day (D-107). The numbers are nobody's policy."""

from datetime import date
from decimal import Decimal
from typing import Any

from app.modules.leave.account import Account
from app.modules.leave.accrual import Service
from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.tests.rules import LONG_AGO, YEAR, book, rule

D = Decimal
YEARLY = LeaveAccrual.YEARLY


def account(*rules: Any, opening: int = 0, **values: Any) -> Account:
    """From 2027 on, of somebody who has been here for long."""
    defaults: dict[str, Any] = {"service": Service(LONG_AGO), "opening": D(opening)}
    return Account(book(*rules), first_year=YEAR, **(defaults | values))


def test_the_balance_is_what_was_given_less_what_was_taken() -> None:
    mine = account(
        rule(24), opening=3, taken={date(2027, 2, 7): D(-2)}, adjusted={date(2027, 2, 10): D(1)}
    )
    assert mine.course(date(2027, 1, 30)).balance == D(3)
    assert mine.course(date(2027, 1, 31)).balance == D(5)
    assert mine.course(date(2027, 2, 7)).balance == D(3)
    assert mine.course(date(2027, 2, 28)).balance == D(6)
    assert mine.course(date(2027, 12, 31)).balance == D(26)


def test_what_is_over_the_carryover_expires_with_the_new_year() -> None:
    capped = rule(21, accrual=YEARLY, carryover_max_days=D(5))
    course = account(capped, opening=12).course(date(2027, 1, 1))
    assert course.expired == {date(2027, 1, 1): D(-7)}
    assert course.accrued == {date(2027, 1, 1): D(21)}
    assert (course.balance, course.carried) == (D(26), D(5))


def test_without_a_limit_everything_is_carried() -> None:
    course = account(rule(21, accrual=YEARLY), opening=12).course(date(2027, 1, 1))
    assert (course.expired, course.balance) == ({}, D(33))


def test_a_carryover_of_none_keeps_nothing() -> None:
    none = rule(21, accrual=YEARLY, carryover_max_days=D(0))
    assert account(none, opening=12).course(date(2027, 1, 1)).balance == D(21)


def test_the_rule_of_the_old_year_decides_what_is_carried() -> None:
    old = rule(21, accrual=YEARLY, carryover_max_days=D(5), ends_on=date(2026, 12, 31))
    new = rule(21, accrual=YEARLY, carryover_max_days=D(0), starts_on=date(2027, 1, 1))
    mine = account(old, new, opening=12)
    assert mine.course(date(2027, 1, 1)).expired == {date(2027, 1, 1): D(-7)}
    assert mine.course(date(2028, 1, 1)).expired[date(2028, 1, 1)] == D(-26)


def test_carried_days_lapse_after_some_months_unless_leave_used_them() -> None:
    lapsing = rule(21, accrual=YEARLY, carryover_expires_after_months=3)
    unused = account(lapsing, opening=5)
    assert unused.course(date(2027, 3, 31)).expired == {}
    assert unused.course(date(2027, 4, 1)).expired == {date(2027, 4, 1): D(-5)}

    some = account(lapsing, opening=5, taken={date(2027, 2, 1): D(-3)})
    assert some.course(date(2027, 4, 1)).expired == {date(2027, 4, 1): D(-2)}

    more = account(lapsing, opening=5, taken={date(2027, 2, 1): D(-8)})
    assert more.course(date(2027, 4, 1)).expired == {}


def test_leave_from_the_day_carried_days_lapse_cannot_use_them() -> None:
    lapsing = rule(21, accrual=YEARLY, carryover_expires_after_months=3)
    late = account(lapsing, opening=5, taken={date(2027, 4, 1): D(-3)})
    course = late.course(date(2027, 4, 1))
    assert (course.expired, course.balance) == ({date(2027, 4, 1): D(-5)}, D(18))


def test_no_more_lapses_than_is_left() -> None:
    """Days taken back by hand don't use what was carried, but they are gone all the same."""
    lapsing = rule(0, accrual=YEARLY, carryover_expires_after_months=3)
    mine = account(lapsing, opening=5, adjusted={date(2027, 2, 1): D(-4)})
    assert mine.course(date(2027, 4, 1)).expired == {date(2027, 4, 1): D(-1)}
    overdrawn = account(lapsing, opening=5, adjusted={date(2027, 2, 1): D(-9)})
    assert overdrawn.course(date(2027, 4, 1)).expired == {}


def test_less_than_nothing_is_carried_as_it_is() -> None:
    capped = rule(21, accrual=YEARLY, carryover_max_days=D(5))
    course = account(capped, opening=-3).course(date(2027, 1, 1))
    assert (course.expired, course.balance, course.carried) == ({}, D(18), D(0))


def test_nothing_expires_once_somebody_has_left() -> None:
    capped = rule(21, accrual=YEARLY, carryover_max_days=D(5), carryover_expires_after_months=3)
    left = account(capped, opening=4, service=Service(LONG_AGO, date(2027, 2, 28)))
    course = left.course(date(2028, 6, 1))
    assert course.expired == {}
    assert course.balance == D("7.50")


def test_leave_asked_for_is_taken_off_as_if_it_were_in_the_ledger() -> None:
    mine = account(rule(24), taken={date(2027, 3, 1): D(-1)})
    asked = {date(2027, 3, 1): D(-1), date(2027, 6, 1): D(-5)}
    course = mine.course(date(2027, 12, 31), asked)
    assert course.after_leave == {date(2027, 3, 1): D(2), date(2027, 6, 1): D(3)}
    assert course.lowest_from(date(2027, 3, 1)) == D(2)
    assert mine.taken == {date(2027, 3, 1): D(-1)}


def test_leave_now_may_be_short_for_leave_that_is_planned_later() -> None:
    yearly = rule(10, accrual=YEARLY)
    planned = account(yearly, taken={date(2027, 9, 1): D(-8)})
    course = planned.course(date(2028, 12, 31), {date(2027, 3, 1): D(-3)})
    assert course.after_leave[date(2027, 3, 1)] == D(7)
    assert course.lowest_from(date(2027, 3, 1)) == D(-1)


def test_days_to_come_count_for_leave_after_them() -> None:
    course = account(rule(24)).course(date(2028, 12, 31), {date(2028, 2, 1): D(-25)})
    assert course.lowest_from(date(2028, 2, 1)) == D(1)


def test_leave_of_a_completed_year_comes_off_what_was_left_of_it() -> None:
    capped = rule(21, accrual=YEARLY, carryover_max_days=D(5))
    course = account(capped, opening=7).course(date(2027, 1, 1), {date(2026, 12, 20): D(-4)})
    assert course.after_leave == {date(2026, 12, 20): D(3)}
    assert (course.expired, course.balance) == ({}, D(24))


def test_nothing_is_after_leave_that_nobody_takes() -> None:
    assert account(rule(24)).course(date(2027, 12, 31)).lowest_from(date(2027, 1, 1)) == D(0)


def test_how_low_the_balance_once_was_no_longer_matters() -> None:
    """Short in March, and made up for since: leave in June is fine."""
    mine = account(
        rule(0, accrual=YEARLY),
        opening=3,
        taken={date(2027, 3, 1): D(-5)},
        adjusted={date(2027, 4, 1): D(10)},
    )
    course = mine.course(date(2027, 12, 31), {date(2027, 6, 1): D(-2)})
    assert course.after_leave == {date(2027, 3, 1): D(-2), date(2027, 6, 1): D(6)}
    assert course.lowest_from(date(2027, 6, 1)) == D(6)
