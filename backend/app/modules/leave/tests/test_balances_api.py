"""What employees have left, and the ledger it comes from (D-107). The numbers are nobody's
policy. It is a Sunday in March 2027; everybody joined on 4 January 2026."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.models import LeaveLedgerEntry
from app.modules.leave.permissions import BALANCES_ADJUST, VIEW
from app.modules.leave.tests.desk import (
    ADJUSTMENTS,
    BALANCES,
    LEDGER,
    NEW_YEAR,
    OWN_BALANCES,
    OWN_LEDGER,
    REQUESTS,
    Desk,
    asking,
)
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

D = Decimal


def keyed() -> dict[str, str]:
    return {"Idempotency-Key": str(uuid.uuid7())}


def adjustment(person: Person, type_id: uuid.UUID, days: str, **more: Any) -> dict[str, Any]:
    return {
        "employee_id": str(person.employee_id),
        "leave_type_id": str(type_id),
        "effective_on": str(NEW_YEAR),
        "days": days,
        "reason": "Left from before",
    } | more


async def test_a_balance_is_the_sum_of_its_ledger(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.leave_type()
    await desk.policy(annual, 12, starts_on=date(2026, 1, 1), carryover_max_days=D(5))
    await desk.settle()
    given = await desk.post(ADJUSTMENTS, hr, adjustment(person, annual, "1.5"), **keyed())
    assert given.status_code == 201, given.text
    await desk.approved(person, approver, asking(annual, 7, 8))
    await desk.asked(person, asking(annual, 14))
    figures = await desk.figures(person, annual)
    assert figures == {
        "carried_over": "11.90",
        "granted": "12.00",
        "adjusted": "1.50",
        "used": "2.00",
        "expired": "6.90",
        "balance": "16.50",
        "pending": "1.00",
        "expiring": None,
    }
    statement = select(func.sum(LeaveLedgerEntry.days)).where(
        LeaveLedgerEntry.employee_id == person.employee_id
    )
    assert await desk.workforce.session.scalar(statement) == D("16.50")


async def test_leave_asked_for_next_year_waits_in_next_years_balance(
    desk: Desk, person: Person, approver: Person
) -> None:
    """One working day of it is still of this year."""
    annual = await desk.annual(12)
    last, first = date(2027, 12, 30), date(2028, 1, 3)
    body = asking(annual, 0) | {"starts_on": str(last), "ends_on": str(first)}
    assert (await desk.asked(person, body))["days"] == "3.00"
    figures = await desk.figures(person, annual)
    assert (figures["pending"], figures["balance"]) == ("1.00", "12.00")


async def test_what_is_still_to_expire_is_named(
    desk: Desk, person: Person, approver: Person
) -> None:
    """As far as approved leave won't use it before."""
    annual = await desk.leave_type()
    await desk.policy(annual, 12, starts_on=date(2026, 1, 1), carryover_expires_after_months=6)
    await desk.settle()
    figures = await desk.figures(person, annual)
    assert figures["expiring"] == {"on": "2027-07-01", "days": "11.90"}
    await desk.approved(person, approver, asking(annual, 7, 8))
    figures = await desk.figures(person, annual)
    assert figures["expiring"] == {"on": "2027-07-01", "days": "9.90"}


async def test_an_employee_sees_what_they_can_ask_for(desk: Desk, person: Person) -> None:
    annual = await desk.leave_type(code="ANNUAL")
    await desk.policy(annual, notice_days=3, max_days_per_request=D(10), document_after_days=5)
    unpaid = await desk.leave_type(code="UNPAID", has_balance=False)
    await desk.policy(unpaid, None, available_after_months=24)
    await desk.leave_type(code="NOBODYS")
    closed = await desk.leave_type(code="CLOSED", status="inactive")
    await desk.policy(closed, 0)
    had = await desk.leave_type(code="HAD", status="inactive")
    await desk.policy(had, 3)
    await desk.settle()
    read = await desk.get(OWN_BALANCES, person)
    assert read["employee"]["id"] == str(person.employee_id)
    assert read["year"] == {"starts_on": "2027-01-01", "ends_on": "2027-12-31"}
    by_code = {each["leave_type"]["code"]: each for each in read["balances"]}
    assert list(by_code) == ["ANNUAL", "HAD", "UNPAID"]
    assert by_code["ANNUAL"]["terms"] == {
        "earliest_start": str(day(3)),
        "max_days_per_request": "10.00",
        "document_after_days": 5,
    }
    assert by_code["UNPAID"]["figures"] is None
    assert by_code["UNPAID"]["terms"]["earliest_start"] == "2028-01-04"
    # Nobody can ask for it any more, but the days are theirs.
    assert by_code["HAD"]["terms"] is None
    assert by_code["HAD"]["figures"]["balance"] == "3.00"


async def test_hr_sees_everybody_in_reach(desk: Desk, person: Person, hr: Caller) -> None:
    annual = await desk.annual(21)
    listed = (await desk.get(BALANCES, hr))["items"]
    [found] = [each for each in listed if each["employee"]["id"] == str(person.employee_id)]
    assert found == await desk.get(f"{BALANCES}/{person.employee_id}", hr)
    assert [each["leave_type"]["id"] for each in found["balances"]] == [str(annual)]
    narrow = desk.workforce.caller(await desk.workforce.person(), VIEW, scope=DataScope.OWN)
    url = f"{BALANCES}/{person.employee_id}"
    denied = await desk.client.get(url, headers=narrow.headers)
    assert denied.status_code == 404
    assert (await desk.get(BALANCES, narrow))["items"] == []


async def test_the_ledger_says_where_every_day_came_from(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual(24)
    leave = await desk.approved(person, approver, asking(annual, 7))
    await desk.post(ADJUSTMENTS, hr, adjustment(person, annual, "-2"), **keyed())
    entries = (await desk.get(OWN_LEDGER, person, sort="created_at"))["items"]
    assert [(each["kind"], each["days"], each["reason"]) for each in entries] == [
        ("accrual", "24.00", None),
        ("usage", "-1.00", None),
        ("adjustment", "-2.00", "Left from before"),
    ]
    assert entries[1]["leave_request"] == {"id": leave["id"], "number": leave["number"]}
    seen = await desk.get(LEDGER, hr, employee_id=str(person.employee_id), kind="usage")
    assert [each["id"] for each in seen["items"]] == [entries[1]["id"]]
    colleague = await desk.person()
    assert (await desk.get(OWN_LEDGER, colleague))["items"] == []


async def test_an_adjustment_may_leave_less_than_nothing(
    desk: Desk, person: Person, hr: Caller
) -> None:
    annual = await desk.annual(1)
    taken = await desk.post(ADJUSTMENTS, hr, adjustment(person, annual, "-2.25"), **keyed())
    assert taken.json()["days"] == "-2.25"
    assert (await desk.figures(person, annual))["balance"] == "-1.25"


@pytest.mark.parametrize(
    ("change", "field", "code"),
    [
        ({"days": "0"}, "days", "out_of_range"),
        ({"effective_on": "2026-12-31"}, "effective_on", "out_of_range"),
        ({"effective_on": "2027-03-08"}, "effective_on", "out_of_range"),
        ({"employee_id": str(uuid.uuid7())}, "employee_id", "invalid_reference"),
        ({"leave_type_id": str(uuid.uuid7())}, "leave_type_id", "invalid_reference"),
        ({"reason": " "}, "reason", "too_short"),
    ],
)
async def test_what_an_adjustment_cannot_be(
    desk: Desk, person: Person, hr: Caller, change: dict[str, str], field: str, code: str
) -> None:
    annual = await desk.annual()
    body = adjustment(person, annual, "1") | change
    refused = await desk.post(ADJUSTMENTS, hr, body, **keyed())
    assert field_errors(refused) == {(field, code)}


async def test_only_a_balance_is_adjusted_and_never_ones_own(desk: Desk, hr: Caller) -> None:
    annual, person = await desk.annual(), await desk.person()
    unpaid = await desk.leave_type(has_balance=False)
    refused = await desk.post(ADJUSTMENTS, hr, adjustment(person, unpaid, "1"), **keyed())
    assert field_errors(refused) == {("leave_type_id", "invalid_reference")}
    own = desk.workforce.caller(person, BALANCES_ADJUST)
    refused = await desk.post(ADJUSTMENTS, own, adjustment(person, annual, "1"), **keyed())
    assert error_code(refused) == (403, "leave.own_leave")


async def test_an_adjustment_needs_a_key(desk: Desk, person: Person, hr: Caller) -> None:
    annual = await desk.annual()
    body = adjustment(person, annual, "1")
    refused = await desk.post(ADJUSTMENTS, hr, body)
    assert error_code(refused) == (400, "malformed_request")
    assert (await desk.figures(person, annual))["adjusted"] == "0.00"


async def test_monthly_days_are_there_once_the_month_is_over(
    desk: Desk, person: Person, approver: Person
) -> None:
    """By March, January's and February's. A leave in May can count on April's as well."""
    monthly = await desk.leave_type()
    await desk.policy(monthly, 12, accrual=LeaveAccrual.MONTHLY)
    await desk.settle()
    assert (await desk.figures(person, monthly))["balance"] == "2.00"
    refused = await desk.post(REQUESTS, person, asking(monthly, 14, 16))
    assert error_code(refused) == (409, "leave.insufficient_balance")
    may = day(70)  # 16 May 2027
    body = asking(monthly, 70, 73) | {"starts_on": str(may)}
    assert (await desk.asked(person, body))["days"] == "4.00"
    desk.now = at("25 10:00")  # 1 April
    await desk.settle()
    assert (await desk.figures(person, monthly))["balance"] == "3.00"
