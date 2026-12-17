"""Leave that won't be taken after all (D-107): the balance and attendance get it back.

Everybody works Sunday to Thursday. It is a Sunday in March, 10:00."""

from decimal import Decimal

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.attendance.tests.timeclock import OWN_DAYS
from app.modules.leave.permissions import REQUESTS_MANAGE, VIEW
from app.modules.leave.tests.desk import NEW_YEAR, REQUESTS, Desk, asking
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

D = Decimal


async def test_approved_leave_is_given_back_before_it_begins(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual(24)
    leave = await desk.approved(person, approver, asking(annual, 7, 8))
    cancelled = await desk.act(person, leave, "cancel")
    assert cancelled.status_code == 200, cancelled.text
    body = cancelled.json()
    assert (body["status"], body["days"]) == ("cancelled", "2.00")
    assert body["cancelled_at"] is not None
    # It was approved, and stays so for whoever approved it.
    assert body["approval"]["status"] == "approved"
    assert (await desk.figures(person, annual))["balance"] == "24.00"
    ledger = await desk.ledger(person, annual)
    assert ledger["usage"] == [(day(7), D(-2)), (day(7), D(2))]
    params = {"start_date": str(day(7)), "end_date": str(day(7))}
    [back] = (await desk.get(OWN_DAYS, person, **params))["days"]
    assert (back["time_off"], back["work"] is None) == (None, False)
    # The days are free again.
    await desk.asked(person, asking(annual, 7, 8))


async def test_leave_is_withdrawn_while_it_is_decided_as_the_workflow_allows(
    desk: Desk, person: Person
) -> None:
    approver = await desk.workforce.person()
    await desk.approved_by(approver, cancellable=False)
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 7))
    refused = await desk.act(person, leave, "cancel")
    assert error_code(refused) == (409, "approvals.cancel_in_review_forbidden")
    await desk.decide(approver, "return")
    returned = await desk.read(person, leave)
    cancelled = await desk.act(person, returned, "cancel", reason="Synthetic reason")
    assert cancelled.json()["status"] == "cancelled"
    assert await desk.ledger(person, annual) == {"accrual": [(NEW_YEAR, D(24))]}


async def test_once_it_begins_only_hr_cancels_it(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7, 8))
    desk.now = at("7 10:00")
    refused = await desk.act(person, leave, "cancel")
    assert error_code(refused) == (409, "leave.already_begun")
    silent = await desk.act(hr, leave, "cancel")
    assert field_errors(silent) == {("reason", "required")}
    cancelled = await desk.act(hr, leave, "cancel", reason="Came to work")
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["confidential"]["cancel_reason"] == "Came to work"
    assert (await desk.figures(person, annual))["balance"] == "24.00"
    # Once.
    again = await desk.act(hr, cancelled.json(), "cancel", reason="Again")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_who_else_may_cancel_approved_leave(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    viewer = desk.workforce.caller(await desk.workforce.person(), VIEW)
    denied = await desk.act(viewer, leave, "cancel", reason="No")
    assert error_code(denied) == (403, "permission_denied")
    elsewhere = await desk.workforce.person()
    narrow = desk.workforce.caller(elsewhere, VIEW)
    desk.workforce.grants.grant(
        elsewhere.user_id, desk.organization_id, REQUESTS_MANAGE, scope=DataScope.OWN
    )
    denied = await desk.act(narrow, leave, "cancel", reason="No")
    assert error_code(denied) == (403, "permission_denied")


async def test_hr_is_like_anybody_for_their_own_leave(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    manager = desk.workforce.caller(person, VIEW, REQUESTS_MANAGE)
    leave = await desk.approved(person, approver, asking(annual, 7))
    desk.now = at("7 10:00")
    refused = await desk.act(manager, leave, "cancel", reason="Mine")
    assert error_code(refused) == (409, "leave.already_begun")


async def test_undecided_leave_of_others_is_for_its_approvers(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 7))
    denied = await desk.act(hr, leave, "cancel", reason="No")
    assert error_code(denied) == (403, "permission_denied")


async def test_cancelling_needs_the_version_one_read(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    stale = await desk.act(person, leave | {"version": leave["version"] - 1}, "cancel")
    assert error_code(stale) == (409, "version_conflict")


async def test_what_comes_back_expires_like_anything_not_carried(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    """Leave of December, cancelled in January: five days are carried at most."""
    annual = await desk.annual(24, carryover_max_days=D(5))
    december = asking(annual, 0) | {"starts_on": "2027-12-19", "ends_on": "2027-12-23"}
    leave = await desk.approved(person, approver, december)
    desk.now = at("310 10:00")  # 11 January 2028
    await desk.settle()
    figures = await desk.figures(person, annual)
    assert (figures["carried_over"], figures["expired"]) == ("19.00", "14.00")
    await desk.act(hr, leave, "cancel", reason="Came to work")
    figures = await desk.figures(person, annual)
    assert (figures["carried_over"], figures["expired"]) == ("24.00", "19.00")
    assert figures["balance"] == "29.00"


async def test_leave_before_the_last_leave_year_stays(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7))
    desk.now = at("700 10:00")  # February 2029
    refused = await desk.act(hr, leave, "cancel", reason="Too late")
    assert error_code(refused) == (409, "leave.too_late")
    assert (await desk.get(f"{REQUESTS}/{leave['id']}", hr))["status"] == "approved"
