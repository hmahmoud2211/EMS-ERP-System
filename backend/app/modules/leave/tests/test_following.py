"""The job that keeps balances and leave in step with the rules, and the event that has it done at
once (D-107). The numbers are nobody's policy.

It is a Sunday in March 2027, in a leave year that began in January. Everybody joined on
4 January 2026."""

import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select, text, update

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.factories import transfer
from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.models import LeavePolicyStep, LeaveSettings
from app.modules.leave.services import following
from app.modules.leave.services.following import emit_due
from app.modules.leave.tests.desk import NEW_YEAR, REQUESTS, Desk, asking
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.api import error_code
from tests.support.jobs import dispatch

D = Decimal
JANUARY = date(2026, 1, 1)


async def closed_through(desk: Desk) -> date | None:
    found = select(LeaveSettings.closed_through).where(
        LeaveSettings.organization_id == desk.organization_id
    )
    return (await desk.workforce.session.execute(found)).scalar_one_or_none()


async def test_what_is_settled_stays_settled(desk: Desk, person: Person) -> None:
    annual = await desk.leave_type()
    await desk.policy(annual, 12, accrual=LeaveAccrual.MONTHLY)
    assert await desk.settle() > 0
    assert await desk.ledger(person, annual) == {
        "accrual": [(date(2027, 1, 31), D(1)), (date(2027, 2, 28), D(1))]
    }
    assert await desk.settle() == 0


async def test_a_clock_that_goes_back_takes_nothing_away(desk: Desk, person: Person) -> None:
    """As when the organization's timezone changes: it is the day before they were given again."""
    annual = await desk.leave_type()
    await desk.policy(annual, 12, accrual=LeaveAccrual.MONTHLY)
    await desk.settle()
    assert await desk.settle(at("-8 10:00")) == 0  # 27 February
    assert len((await desk.ledger(person, annual))["accrual"]) == 2


async def test_a_job_that_was_off_for_months_makes_up_for_them(desk: Desk, person: Person) -> None:
    monthly = await desk.leave_type()
    await desk.policy(monthly, 12, accrual=LeaveAccrual.MONTHLY)
    desk.now = at("130 10:00")  # 15 July
    await desk.settle()
    assert len((await desk.ledger(person, monthly))["accrual"]) == 6
    assert (await desk.figures(person, monthly))["balance"] == "6.00"


async def test_a_new_leave_year_expires_what_is_not_carried(desk: Desk, person: Person) -> None:
    annual = await desk.annual(12, carryover_max_days=D(5))
    assert await closed_through(desk) == date(2026, 12, 31)
    desk.now = at("305 10:00")  # 6 January 2028
    await desk.settle()
    assert await desk.ledger(person, annual) == {
        "accrual": [(NEW_YEAR, D(12)), (date(2028, 1, 1), D(12))],
        "expiry": [(date(2028, 1, 1), D(-7))],
    }
    assert await closed_through(desk) == date(2027, 12, 31)
    figures = await desk.figures(person, annual)
    assert (figures["carried_over"], figures["expired"]) == ("12.00", "7.00")
    assert (figures["granted"], figures["balance"]) == ("12.00", "17.00")


async def test_a_completed_year_is_never_rated_again(desk: Desk, person: Person) -> None:
    """What was counted by one branch's policy stays, wherever the employee goes afterwards."""
    annual, over = await desk.leave_type(), date(2026, 12, 31)
    await desk.policy(annual, 12, starts_on=JANUARY, ends_on=over)
    await desk.policy(annual, 12)
    other = await branch(desk)
    await desk.policy(annual, 50, starts_on=JANUARY, ends_on=over, branch_id=other)
    await desk.settle()
    before = await desk.ledger(person, annual)
    assert before["accrual"][0] == (date(2026, 1, 4), D("11.90"))
    await transfer(desk.workforce.session, person.employee_id, other)
    assert await desk.settle() == 0
    assert await desk.ledger(person, annual) == before


async def branch(desk: Desk) -> uuid.UUID:
    """Another of the organization's."""
    made = await desk.workforce.staff.factories.branches.create(
        desk.workforce.session, organization_id=desk.organization_id
    )
    branch_id: uuid.UUID = made.id
    await desk.workforce.session.commit()
    return branch_id


async def test_whoever_moves_to_a_branch_gets_its_days(desk: Desk, person: Person) -> None:
    annual = await desk.annual(12)
    elsewhere = await branch(desk)
    await desk.policy(annual, 18, branch_id=elsewhere)
    assert await desk.settle() == 0
    await transfer(desk.workforce.session, person.employee_id, elsewhere)
    assert await desk.settle() == 1
    ledger = await desk.ledger(person, annual)
    assert ledger["accrual"] == [(NEW_YEAR, D(12)), (NEW_YEAR, D(6))]


async def test_whoever_left_gets_nothing_for_the_rest_of_the_year(
    desk: Desk, person: Person
) -> None:
    """Yearly days are given for the part of the year that was worked."""
    annual = await desk.annual(12)
    leaving = {"left_on": date(2027, 2, 28)}
    await set_status(desk.workforce.session, person.employee_id, "left", **leaving)
    await desk.workforce.session.commit()
    assert await desk.settle() == 1
    ledger = await desk.ledger(person, annual)
    assert ledger["accrual"] == [(NEW_YEAR, D(12)), (NEW_YEAR, D(-10))]
    # Nothing that is left expires: what becomes of it is for payroll.
    desk.now = at("310 10:00")
    await desk.settle()
    assert await desk.ledger(person, annual) == ledger


async def test_nothing_happens_while_the_module_is_off(
    desk: Desk, person: Person, registry: ModuleRegistry
) -> None:
    annual = await desk.leave_type()
    await desk.policy(annual)
    flag = registry.feature_flags["module.leave"]
    registry.feature_flags["module.leave"] = type(flag)(flag.key, default=False)
    assert await desk.settle() == 0
    assert await desk.ledger(person, annual) == {}


async def test_each_organization_by_itself(
    desk: Desk, person: Person, elsewhere: Workforce
) -> None:
    annual = await desk.annual()
    stranger = await elsewhere.person()
    assert len((await desk.ledger(person, annual))["accrual"]) == 1
    assert await desk.ledger(stranger, annual) == {}


async def test_a_changed_rule_is_followed_at_once(
    desk: Desk, person: Person, registry: ModuleRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Some employees at a time, each in a transaction of its own."""
    monkeypatch.setattr(following, "BATCH_SIZE", 1)
    annual = await desk.leave_type()
    colleague = await desk.person()
    await desk.policy(annual, 12)
    await emit_due(desk.workforce.session, desk.organization_id)
    # One event, then one for each employee: the organization's first one is the third.
    assert (await dispatch(desk.workforce.session, registry)).total() == 1 + 3
    for each in (person, colleague):
        assert await desk.ledger(each, annual) == {"accrual": [(NEW_YEAR, D(12))]}


# Approved leave, counted again


async def test_leave_is_counted_again_where_the_plan_changed(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7, 9))
    await desk.workforce.given(person, None, day(8))
    assert await desk.settle() == 1
    assert (await desk.read(person, leave))["days"] == "2.00"
    ledger = await desk.ledger(person, annual)
    assert ledger["usage"] == [(day(7), D(-3)), (day(7), D(1))]
    assert (await desk.figures(person, annual))["used"] == "2.00"
    assert await desk.settle() == 0


async def test_leave_may_come_to_nothing(desk: Desk, person: Person, approver: Person) -> None:
    """Every day of it was given off: the leave stays, and takes nothing."""
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    await desk.workforce.given(person, None, day(7))
    await desk.settle()
    read = await desk.read(person, leave)
    assert (read["status"], read["days"], read["counted_days"]) == ("approved", "0.00", [])
    assert (await desk.figures(person, annual))["balance"] == "24.00"


async def test_leave_that_is_long_over_stays_as_it_was_counted(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    await desk.workforce.given(person, None, day(7))
    desk.now = at("15 10:00")
    assert await desk.settle() == 0
    assert (await desk.read(person, leave))["days"] == "1.00"


async def test_leave_stays_as_counted_while_nothing_plans_its_days(
    desk: Desk, approver: Person, hr: Caller
) -> None:
    person = await desk.workforce.person()
    calendar = await desk.workforce.work_calendar(is_default=True)
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    none = text("UPDATE work_calendars SET is_default = false WHERE id = :id")
    await desk.workforce.session.execute(none, {"id": calendar})
    await desk.workforce.session.commit()
    assert await desk.settle() == 0
    assert (await desk.read(person, leave))["days"] == "1.00"


async def test_a_balance_that_a_changed_rule_overdrew_refuses_more(
    desk: Desk, person: Person, approver: Person
) -> None:
    """Approved leave stays; the balance goes below nothing, and no more can be asked for."""
    annual = await desk.leave_type()
    policy_id = await desk.policy(annual, 5)
    await desk.settle()
    await desk.approved(person, approver, asking(annual, 7, 11))
    of_it = LeavePolicyStep.leave_policy_id == policy_id
    await desk.workforce.session.execute(update(LeavePolicyStep).where(of_it).values(days=D(2)))
    await desk.workforce.session.commit()
    await desk.settle()
    assert (await desk.figures(person, annual))["balance"] == "-3.00"
    refused = await desk.post(REQUESTS, person, asking(annual, 14))
    assert error_code(refused) == (409, "leave.insufficient_balance")
