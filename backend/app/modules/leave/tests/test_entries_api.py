"""Leave that HR enters (D-107). Everybody works Sunday to Thursday. It is a Sunday in March."""

from decimal import Decimal
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce, at
from app.modules.employees.tests.factories import suspend
from app.modules.leave.permissions import REQUESTS_MANAGE
from app.modules.leave.tests.desk import ENTRIES, REQUESTS, Desk, asking
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

D = Decimal


def entry(person: Person, *days: Any, **more: Any) -> dict[str, Any]:
    return asking(*days, **({"reason": "Called in sick"} | more)) | {
        "employee_id": str(person.employee_id)
    }


async def test_what_hr_enters_counts_at_once(desk: Desk, person: Person, hr: Caller) -> None:
    """No approval, and none of what the policy asks of whoever asks."""
    sick = await desk.annual(10, notice_days=30, max_days_per_request=D(1), document_after_days=0)
    response = await desk.post(ENTRIES, hr, entry(person, sick, -3, 1))
    assert response.status_code == 201, response.text
    leave = response.json()
    assert response.headers["Location"].endswith(f"{REQUESTS}/{leave['id']}")
    assert (leave["status"], leave["origin"], leave["approval"]) == ("approved", "entry", None)
    assert (leave["number"], leave["days"]) == ("LVE-2027-00001", "3.00")
    assert leave["confidential"]["reason"] == "Called in sick"
    figures = await desk.figures(person, sick)
    assert (figures["balance"], figures["used"]) == ("7.00", "3.00")
    assert (await desk.read(person, leave))["id"] == leave["id"]


async def test_the_balance_still_counts(desk: Desk, person: Person, hr: Caller) -> None:
    annual = await desk.annual(2)
    refused = await desk.post(ENTRIES, hr, entry(person, annual, 0, 2))
    assert error_code(refused) == (409, "leave.insufficient_balance")


async def test_a_type_without_a_balance_needs_no_policy(
    desk: Desk, person: Person, hr: Caller
) -> None:
    unpaid = await desk.leave_type(has_balance=False)
    entered = await desk.post(ENTRIES, hr, entry(person, unpaid, 0, 2))
    assert entered.status_code == 201, entered.text


async def test_nobody_enters_their_own(desk: Desk, hr: Caller, workforce: Workforce) -> None:
    annual, person = await desk.annual(), await desk.person()
    manager = workforce.caller(person, REQUESTS_MANAGE)
    refused = await desk.post(ENTRIES, manager, entry(person, annual, 0))
    assert error_code(refused) == (403, "leave.own_leave")


async def test_only_for_the_employees_in_reach(
    desk: Desk, person: Person, hr: Caller, elsewhere: Workforce
) -> None:
    annual = await desk.annual()
    stranger = await elsewhere.person()
    refused = await desk.post(ENTRIES, hr, entry(stranger, annual, 0))
    assert field_errors(refused) == {("employee_id", "invalid_reference")}
    narrow = desk.workforce.caller(
        await desk.workforce.person(), REQUESTS_MANAGE, scope=DataScope.OWN
    )
    refused = await desk.post(ENTRIES, narrow, entry(person, annual, 0))
    assert field_errors(refused) == {("employee_id", "invalid_reference")}


async def test_leave_never_overlaps_other_leave(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    await desk.asked(person, asking(annual, 1, 2))
    refused = await desk.post(ENTRIES, hr, entry(person, annual, 2, 3))
    assert error_code(refused) == (409, "leave.overlap")


async def test_as_far_back_as_the_last_leave_year(desk: Desk, person: Person, hr: Caller) -> None:
    annual = await desk.leave_type()
    await desk.policy(annual, 12, starts_on=at("-400 10:00").date())
    await desk.settle()
    last_year = entry(person, annual, 0) | {"starts_on": "2026-11-01", "ends_on": "2026-11-02"}
    entered = await desk.post(ENTRIES, hr, last_year)
    assert entered.status_code == 201, entered.text
    figures = await desk.figures(person, annual)
    # Twelve less four days of January, when nobody had joined yet, and two taken.
    assert (figures["carried_over"], figures["balance"]) == ("9.90", "21.90")
    before = last_year | {"starts_on": "2025-12-30", "ends_on": "2025-12-31"}
    refused = await desk.post(ENTRIES, hr, before)
    assert field_errors(refused) == {("starts_on", "out_of_range")}


@pytest.mark.parametrize("joined", [True, False])
async def test_only_for_days_of_employment(
    desk: Desk, person: Person, hr: Caller, joined: bool
) -> None:
    """Whoever is suspended can still have leave entered, but can't ask for any."""
    unpaid = await desk.leave_type(has_balance=False)
    await desk.policy(unpaid, None, starts_on=at("-500 10:00").date())
    if joined:
        await suspend(desk.workforce.session, person.employee_id)
        await desk.workforce.session.commit()
        asked = await desk.post(REQUESTS, person, asking(unpaid, 1))
        assert error_code(asked) == (409, "leave.not_employed")
        entered = await desk.post(ENTRIES, hr, entry(person, unpaid, 1))
        assert entered.status_code == 201, entered.text
    else:
        early = entry(person, unpaid, 0) | {"starts_on": "2026-01-02", "ends_on": "2026-01-05"}
        refused = await desk.post(ENTRIES, hr, early)
        assert error_code(refused) == (409, "leave.not_employed")


async def test_a_reason_is_always_given(desk: Desk, person: Person, hr: Caller) -> None:
    annual = await desk.annual()
    body = entry(person, annual, 0)
    del body["reason"]
    refused = await desk.post(ENTRIES, hr, body)
    assert field_errors(refused) == {("reason", "required")}
