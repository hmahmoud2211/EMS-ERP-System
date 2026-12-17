"""Leave that employees ask for, over the API, with the real approval engine (D-107).

Everybody works Sunday to Thursday. It is a Sunday in March, 10:00. The numbers are nobody's
policy."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.attendance.tests.timeclock import OWN_DAYS
from app.modules.leave.permissions import VIEW
from app.modules.leave.tests.desk import (
    NEW_YEAR,
    OWN_REQUESTS,
    PREVIEW,
    REQUESTS,
    Desk,
    asking,
)
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

D = Decimal


async def previewed(desk: Desk, person: Person, body: dict[str, Any]) -> dict[str, Any]:
    response = await desk.post(PREVIEW, person, body)
    assert response.status_code == 200, response.text
    preview: dict[str, Any] = response.json()
    return preview


async def test_approved_leave_is_taken_off_the_balance(
    desk: Desk, person: Person, approver: Person
) -> None:
    """Thursday to Monday: the Friday and the Saturday aren't taken."""
    annual = await desk.annual(24)
    leave = await desk.asked(person, asking(annual, 4, 8, reason="Synthetic reason"))
    assert leave["number"] == "LVE-2027-00001"
    assert (leave["status"], leave["origin"], leave["days"]) == ("in_review", "request", "3.00")
    assert [(each["leave_date"], each["days"]) for each in leave["counted_days"]] == [
        ("2027-03-11", "1.00"),
        ("2027-03-14", "1.00"),
        ("2027-03-15", "1.00"),
    ]
    assert leave["confidential"]["reason"] == "Synthetic reason"
    before = await desk.figures(person, annual)
    assert (before["balance"], before["pending"], before["used"]) == ("24.00", "3.00", "0.00")

    assert (await desk.decide(approver)).status_code == 200
    after = await desk.read(person, leave)
    assert (after["status"], after["approval"]["status"]) == ("approved", "approved")
    assert after["decided_at"] is not None
    figures = await desk.figures(person, annual)
    assert (figures["balance"], figures["pending"], figures["used"]) == ("21.00", "0.00", "3.00")
    ledger = await desk.ledger(person, annual)
    assert ledger == {"accrual": [(NEW_YEAR, D(24))], "usage": [(day(4), D(-3))]}


async def test_attendance_no_longer_expects_whoever_is_on_leave(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.leave_type(allows_half_days=True)
    await desk.policy(annual)
    await desk.approved(person, approver, asking(annual, 0, 1, ends_midday=True))
    params = {"start_date": str(day(0)), "end_date": str(day(2))}
    days = (await desk.get(OWN_DAYS, person, **params))["days"]
    assert [each["time_off"] for each in days] == ["full", "morning", None]
    assert [each["work"] is None for each in days] == [True, False, False]


async def test_a_rejected_leave_takes_nothing(desk: Desk, person: Person, approver: Person) -> None:
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 4))
    await desk.decide(approver, "reject")
    assert (await desk.read(person, leave))["status"] == "rejected"
    figures = await desk.figures(person, annual)
    assert (figures["balance"], figures["pending"]) == ("24.00", "0.00")
    # Its days can be asked for again.
    await desk.asked(person, asking(annual, 4))


async def test_a_returned_leave_is_sent_again_with_other_days(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual, other = await desk.annual(), await desk.annual()
    leave = await desk.asked(person, asking(annual, 4))
    await desk.decide(approver, "return")
    returned = await desk.read(person, leave)
    assert returned["status"] == "returned"
    # Meanwhile it keeps its days.
    again = await desk.post(REQUESTS, person, asking(annual, 4))
    assert error_code(again) == (409, "leave.overlap")

    sent = await desk.act(person, returned, "resubmit", **asking(other, 4, 8, reason="Other"))
    assert sent.status_code == 200, sent.text
    assert (sent.json()["status"], sent.json()["days"]) == ("in_review", "3.00")
    assert sent.json()["leave_type"]["id"] == str(other)
    assert sent.json()["number"] == leave["number"]
    assert (await desk.decide(approver)).status_code == 200
    assert (await desk.figures(person, other))["used"] == "3.00"
    assert (await desk.figures(person, annual))["used"] == "0.00"


async def test_only_a_returned_leave_can_be_changed(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 4))
    refused = await desk.act(person, leave, "resubmit", **asking(annual, 5))
    assert error_code(refused) == (409, "invalid_state_transition")


async def test_a_preview_says_what_a_leave_would_come_to(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual(24)
    await desk.asked(person, asking(annual, 1))
    preview = await previewed(desk, person, asking(annual, 4, 8))
    assert (preview["days"], preview["refusal"]) == ("3.00", None)
    [effect] = preview["effects"]
    assert effect["leave_type"]["id"] == str(annual)
    assert effect["effective_on"] == str(day(4))
    # The one that waits to be decided is counted as well.
    assert (effect["before"], effect["days"], effect["after"]) == ("23.00", "3.00", "20.00")
    assert len((await desk.get(OWN_REQUESTS, person))["items"]) == 1


async def test_a_preview_says_why_a_leave_would_be_refused(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual(24, notice_days=7)
    preview = await previewed(desk, person, asking(annual, 4))
    assert preview["days"] == "1.00"
    assert preview["refusal"] == {
        "code": "leave.too_soon",
        "message": "This leave has to be asked for earlier.",
        "field": "starts_on",
        "params": {"min": str(day(7))},
    }
    refused = await desk.post(REQUESTS, person, asking(annual, 4))
    assert error_code(refused) == (409, "leave.too_soon")
    assert field_errors(refused) == {("starts_on", "out_of_range")}


async def test_leave_needs_enough_days(desk: Desk, person: Person, approver: Person) -> None:
    """With what waits to be decided, and what was approved for later."""
    annual = await desk.annual(5)
    await desk.approved(person, approver, asking(annual, 28, 29))
    await desk.asked(person, asking(annual, 35))
    refused = await desk.post(REQUESTS, person, asking(annual, 7, 9))
    assert error_code(refused) == (409, "leave.insufficient_balance")
    await desk.asked(person, asking(annual, 7, 8))


async def test_the_balance_is_looked_at_again_as_leave_is_approved(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual(3)
    leave = await desk.asked(person, asking(annual, 7, 9))
    body = {"employee_id": str(person.employee_id), "reason": "Synthetic reason"}
    taken = await desk.post(
        "/api/v1/leave-adjustments",
        hr,
        body | {"leave_type_id": str(annual), "effective_on": str(day(0)), "days": "-1"},
        **{"Idempotency-Key": str(uuid.uuid7())},
    )
    assert taken.status_code == 201, taken.text
    refused = await desk.decide(approver)
    assert error_code(refused) == (409, "leave.insufficient_balance")
    assert (await desk.read(person, leave))["status"] == "in_review"
    assert (await desk.decide(approver, "return")).status_code == 200


async def test_what_was_asked_in_time_can_be_approved_late(
    desk: Desk, person: Person, approver: Person
) -> None:
    """Five days' notice were given. The approver took four of them."""
    annual = await desk.annual(notice_days=5)
    leave = await desk.asked(person, asking(annual, 7))
    desk.now = at("4 10:00")
    too_soon = await desk.post(REQUESTS, person, asking(annual, 8))
    assert error_code(too_soon) == (409, "leave.too_soon")
    assert (await desk.decide(approver)).status_code == 200
    assert (await desk.read(person, leave))["status"] == "approved"


async def test_days_are_counted_again_as_leave_is_approved(
    desk: Desk, person: Person, approver: Person
) -> None:
    """The Monday was given off meanwhile."""
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 7, 8))
    assert leave["days"] == "2.00"
    await desk.workforce.given(person, None, day(8))
    await desk.decide(approver)
    assert (await desk.read(person, leave))["days"] == "1.00"
    assert (await desk.figures(person, annual))["used"] == "1.00"


async def test_leave_that_lasts_into_the_next_leave_year_takes_from_both(
    desk: Desk, person: Person, approver: Person
) -> None:
    """From 29 December 2027, a Wednesday, to 3 January 2028, a Monday: two days of each."""
    annual = await desk.annual(24, carryover_max_days=D(2))
    first, last = date(2027, 12, 29), date(2028, 1, 3)
    body = asking(annual, 0) | {"starts_on": str(first), "ends_on": str(last)}
    [old, new] = (await previewed(desk, person, body))["effects"]
    assert (old["effective_on"], old["days"], old["after"]) == (str(first), "2.00", "22.00")
    # Two of what was left are carried over, and 24 are given.
    assert (new["effective_on"], new["before"], new["after"]) == ("2028-01-01", "26.00", "24.00")
    await desk.approved(person, approver, body)
    ledger = await desk.ledger(person, annual)
    assert ledger["usage"] == [(first, D(-2)), (date(2028, 1, 1), D(-2))]
    assert (await desk.figures(person, annual))["used"] == "2.00"


async def test_a_type_may_be_taken_off_another_one_as_well(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual(10)
    casual = await desk.leave_type(also_deducts_from_id=annual)
    await desk.policy(casual, 3)
    await desk.settle()
    preview = await previewed(desk, person, asking(casual, 7, 8))
    assert [
        (each["leave_type"]["id"], each["before"], each["after"]) for each in preview["effects"]
    ] == [(str(casual), "3.00", "1.00"), (str(annual), "10.00", "8.00")]
    await desk.approved(person, approver, asking(casual, 7, 8))
    assert (await desk.figures(person, annual))["balance"] == "8.00"
    assert (await desk.figures(person, casual))["balance"] == "1.00"
    await desk.approved(person, approver, asking(annual, 14, 21))
    short = await desk.post(REQUESTS, person, asking(casual, 28))
    assert short.status_code == 201, short.text
    none_left = await desk.post(REQUESTS, person, asking(annual, 35, 36))
    assert error_code(none_left) == (409, "leave.insufficient_balance")


async def test_a_type_without_a_balance_has_only_its_rules(
    desk: Desk, person: Person, approver: Person
) -> None:
    unpaid = await desk.leave_type(has_balance=False, is_paid=False)
    await desk.policy(unpaid, None, max_days_per_request=D(3))
    preview = await previewed(desk, person, asking(unpaid, 7, 9))
    assert (preview["days"], preview["effects"], preview["refusal"]) == ("3.00", [], None)
    await desk.approved(person, approver, asking(unpaid, 7, 9))
    assert await desk.ledger(person, unpaid) == {}
    longer = await desk.post(REQUESTS, person, asking(unpaid, 14, 17))
    assert error_code(longer) == (409, "leave.too_long")


async def test_calendar_days_count_days_off_too(
    desk: Desk, person: Person, approver: Person
) -> None:
    long_one = await desk.leave_type(day_count="calendar_days")
    await desk.policy(long_one, 90)
    leave = await desk.asked(person, asking(long_one, 4, 10))
    assert leave["days"] == "7.00"


async def test_half_days_are_for_types_that_allow_them(
    desk: Desk, person: Person, approver: Person
) -> None:
    whole, halves = await desk.annual(), await desk.leave_type(allows_half_days=True)
    await desk.policy(halves)
    refused = await desk.post(REQUESTS, person, asking(whole, 4, starts_midday=True))
    assert field_errors(refused) == {("starts_midday", "invalid_choice")}
    morning = await desk.asked(person, asking(halves, 4, ends_midday=True))
    assert morning["days"] == "0.50"
    afternoon = await desk.asked(person, asking(halves, 4, starts_midday=True))
    assert [each["part"] for each in afternoon["counted_days"]] == ["afternoon"]
    nothing = await desk.post(
        REQUESTS, person, asking(halves, 5, starts_midday=True, ends_midday=True)
    )
    assert field_errors(nothing) == {("ends_midday", "invalid_choice")}


@pytest.mark.parametrize(
    ("first", "last", "field"),
    [
        (date(2027, 3, 9), date(2027, 3, 8), "ends_on"),
        (date(2025, 12, 31), date(2026, 1, 1), "starts_on"),
        (date(2028, 12, 31), date(2029, 1, 1), "ends_on"),
        (date(2027, 3, 8), date(2028, 3, 9), "ends_on"),
    ],
)
async def test_days_are_within_reach(
    desk: Desk, person: Person, approver: Person, first: date, last: date, field: str
) -> None:
    """In order, no longer than a year, and to the end of the next leave year."""
    annual = await desk.annual()
    body = asking(annual, 0) | {"starts_on": str(first), "ends_on": str(last)}
    for url in (REQUESTS, PREVIEW):
        refused = await desk.post(url, person, body)
        assert refused.status_code == 422
        assert field_errors(refused) == {(field, "out_of_range")}


async def test_days_that_nobody_works_need_no_leave(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    refused = await desk.post(REQUESTS, person, asking(annual, 5, 6))
    assert error_code(refused) == (409, "leave.no_days")


async def test_without_a_schedule_or_a_calendar_days_cannot_be_counted(
    desk: Desk, approver: Person
) -> None:
    annual, nobody_knows = await desk.annual(), await desk.workforce.person()
    refused = await desk.post(REQUESTS, nobody_knows, asking(annual, 7))
    assert error_code(refused) == (409, "leave.no_work_calendar")


async def test_a_holiday_inside_a_leave_is_not_taken(desk: Desk, approver: Person) -> None:
    annual, person = await desk.annual(), await desk.workforce.person()
    calendar = await desk.workforce.work_calendar(is_default=True)
    await desk.workforce.holiday(calendar, day(8))
    leave = await desk.asked(person, asking(annual, 7, 9))
    assert leave["days"] == "2.00"


async def test_no_leave_without_a_policy(desk: Desk, person: Person, approver: Person) -> None:
    sick = await desk.leave_type()
    refused = await desk.post(REQUESTS, person, asking(sick, 7))
    assert error_code(refused) == (409, "leave.no_policy")


async def test_an_inactive_type_cannot_be_asked_for(
    desk: Desk, person: Person, approver: Person
) -> None:
    old = await desk.leave_type(status="inactive")
    await desk.policy(old)
    refused = await desk.post(REQUESTS, person, asking(old, 7))
    assert field_errors(refused) == {("leave_type_id", "inactive_reference")}
    unknown = await desk.post(REQUESTS, person, asking(uuid.uuid7(), 7))
    assert field_errors(unknown) == {("leave_type_id", "invalid_reference")}


async def test_leave_cannot_be_approved_without_a_request_type(desk: Desk, person: Person) -> None:
    annual = await desk.annual()
    refused = await desk.post(REQUESTS, person, asking(annual, 7))
    assert error_code(refused) == (409, "leave.approval_unavailable")


async def test_whoever_is_no_employee_has_no_leave(desk: Desk, approver: Person) -> None:
    annual = await desk.annual()
    outsider = Caller(uuid.uuid7(), desk.organization_id)
    response = await desk.post(PREVIEW, outsider, asking(annual, 7))
    assert response.status_code in {401, 403, 404}


async def test_who_may_read_a_leave_and_what_it_is_for(
    desk: Desk, person: Person, approver: Person
) -> None:
    """The kind and the days are for whoever sees leave; the reason only for who decides it, and
    for whoever may see leave documents."""
    annual = await desk.annual()
    leave = await desk.asked(person, asking(annual, 7, reason="Synthetic reason"))
    colleague = await desk.person()
    url = f"{REQUESTS}/{leave['id']}"
    denied = await desk.client.get(url, headers=desk.caller(colleague).headers)
    assert denied.status_code == 404

    viewer = desk.workforce.caller(await desk.workforce.person(), VIEW)
    assert (await desk.read(viewer, leave))["confidential"] is None
    holder = desk.workforce.caller(await desk.workforce.person(), VIEW, "leave.documents.view")
    for reader in (approver, holder, person):
        seen = await desk.read(reader, leave)
        assert seen["confidential"]["reason"] == "Synthetic reason"
    narrow = desk.workforce.caller(
        await desk.workforce.person(), VIEW, "leave.documents.view", scope=DataScope.OWN
    )
    denied = await desk.client.get(url, headers=narrow.headers)
    assert denied.status_code == 404


async def test_lists_never_say_what_a_leave_is_for(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    await desk.asked(await desk.person(), asking(annual, 7))
    await desk.asked(person, asking(annual, 7, reason="Synthetic reason"))
    [own] = (await desk.get(OWN_REQUESTS, person))["items"]
    [seen] = (await desk.get(REQUESTS, hr, employee_id=str(person.employee_id)))["items"]
    assert own == seen
    assert "Synthetic reason" not in str(own)
    assert (await desk.get(REQUESTS, hr, q="Synthetic reason"))["items"] == []
    assert len((await desk.get(REQUESTS, hr, q="LVE-2027"))["items"]) == 2
    employee = own["employee"]
    for term in (own["number"], employee["full_name_en"], employee["employee_code"]):
        assert (await desk.get(REQUESTS, hr, q=term))["items"] == [own], term


async def test_a_policy_is_the_one_in_force_on_the_first_day(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.leave_type()
    await desk.policy(annual, 12, ends_on=day(10), max_days_per_request=D(1))
    await desk.policy(annual, 12, starts_on=day(11), max_days_per_request=D(3))
    refused = await desk.post(REQUESTS, person, asking(annual, 7, 8))
    assert error_code(refused) == (409, "leave.too_long")
    await desk.asked(person, asking(annual, 14, 16))


async def test_late_leave_is_asked_for_within_the_days_allowed(
    desk: Desk, person: Person, approver: Person
) -> None:
    sick = await desk.annual(10, backdated_days=3)
    desk.now = at("10 10:00")
    late = await desk.post(REQUESTS, person, asking(sick, 4))
    assert error_code(late) == (409, "leave.too_late")
    leave = await desk.approved(person, approver, asking(sick, 7))
    assert leave["status"] == "approved"
