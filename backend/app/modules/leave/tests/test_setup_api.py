"""The kinds of leave, their rules, and the leave year (D-107). The numbers are nobody's policy.

It is a Sunday in March 2027, in a leave year that began in January."""

import uuid
from datetime import date
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce
from app.modules.leave.models import LeavePolicy
from app.modules.leave.tests.desk import NEW_YEAR, OWN_BALANCES, POLICIES, SETTINGS, TYPES, Desk
from app.shared.models.outbox import OutboxEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

LAST_YEAR = date(2026, 1, 1)


def terms(type_id: uuid.UUID, **changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "leave_type_id": str(type_id),
        "starts_on": str(NEW_YEAR),
        "accrual": "yearly",
        "steps": [{"after_months": 0, "days": "12"}, {"after_months": 60, "days": "15.5"}],
    }
    return body | changes


async def created(desk: Desk, hr: Caller, url: str, body: dict[str, Any]) -> dict[str, Any]:
    response = await desk.post(url, hr, body)
    assert response.status_code == 201, response.text
    record: dict[str, Any] = response.json()
    return record


async def changed(desk: Desk, hr: Caller, record_id: Any, **changes: Any) -> Any:
    url = f"{POLICIES}/{record_id}"
    version = (await desk.get(url, hr))["version"]
    return await desk.client.patch(url, headers=hr.headers, json={"version": version} | changes)


# Types


async def test_a_type_says_how_it_counts(desk: Desk, hr: Caller) -> None:
    annual = await created(desk, hr, TYPES, {"code": "ANNUAL", "name_en": "Synthetic annual"})
    expected = {"is_paid": True, "has_balance": True, "day_count": "working_days"}
    assert {key: annual[key] for key in expected} == expected
    assert (annual["allows_half_days"], annual["also_deducts_from_id"]) == (False, None)
    casual = {"code": "CASUAL", "name_ar": "تجريبي", "also_deducts_from_id": annual["id"]}
    deducting = await created(desk, hr, TYPES, casual | {"allows_half_days": True})
    assert deducting["also_deducts_from_id"] == annual["id"]
    taken = await desk.post(TYPES, hr, {"code": "ANNUAL", "name_en": "Another"})
    assert field_errors(taken) == {("code", "not_unique")}


@pytest.mark.parametrize(
    "values",
    [{"has_balance": False}, {"also_deducts_from_id": ...}, {"status": "inactive"}, None],
)
async def test_a_type_is_only_taken_off_one_that_can_bear_it(
    desk: Desk, hr: Caller, elsewhere: Workforce, values: dict[str, Any] | None
) -> None:
    """One with a balance of its own, active, and taken off nothing itself."""
    if values is None:
        other = uuid.uuid7()
    else:
        if "also_deducts_from_id" in values:
            values = {"also_deducts_from_id": await desk.leave_type()}
        other = await desk.leave_type(**values)
    body = {"code": "CASUAL", "name_en": "X", "also_deducts_from_id": str(other)}
    refused = await desk.post(TYPES, hr, body)
    [(field, code)] = field_errors(refused)
    assert field == "also_deducts_from_id"
    assert code in {"invalid_choice", "inactive_reference", "invalid_reference"}


async def test_how_a_type_counts_never_changes(desk: Desk, hr: Caller) -> None:
    url = f"{TYPES}/{await desk.leave_type()}"
    for change in (
        {"has_balance": False},
        {"day_count": "calendar_days"},
        {"also_deducts_from_id": None},
    ):
        refused = await desk.client.patch(url, headers=hr.headers, json={"version": 1} | change)
        assert refused.status_code == 422, change
    renamed = await desk.client.patch(
        url, headers=hr.headers, json={"version": 1, "name_en": "Other", "is_paid": False}
    )
    assert (renamed.json()["name_en"], renamed.json()["is_paid"]) == ("Other", False)


async def test_a_type_in_use_is_deactivated_not_deleted(desk: Desk, hr: Caller) -> None:
    used, unused = await desk.annual(), await desk.leave_type()
    refused = await desk.client.delete(f"{TYPES}/{used}", headers=hr.headers)
    assert error_code(refused) == (409, "record_in_use")
    off = await desk.post(f"{TYPES}/{used}/actions/deactivate", hr, {"version": 1})
    assert off.json()["status"] == "inactive"
    gone = await desk.client.delete(f"{TYPES}/{unused}", headers=hr.headers)
    assert gone.status_code == 204
    listed = await desk.get(TYPES, hr, status="inactive")
    assert [each["id"] for each in listed["items"]] == [str(used)]


# Policies


async def test_a_policy_gives_way_to_the_next(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()
    first = await created(desk, hr, POLICIES, terms(annual, notice_days=3))
    assert (first["ends_on"], first["branch"], first["notice_days"]) == (None, None, 3)
    assert first["steps"] == [
        {"after_months": 0, "days": "12.00"},
        {"after_months": 60, "days": "15.50"},
    ]
    second = await created(desk, hr, POLICIES, terms(annual, starts_on="2027-07-01"))
    ended = await desk.get(f"{POLICIES}/{first['id']}", hr)
    assert (ended["ends_on"], ended["version"]) == ("2027-06-30", first["version"] + 1)
    listed = await desk.get(POLICIES, hr, leave_type_id=str(annual))
    assert [each["id"] for each in listed["items"]] == [second["id"], first["id"]]


async def test_a_branch_may_have_its_own(desk: Desk, hr: Caller, elsewhere: Workforce) -> None:
    annual = await desk.leave_type()
    await created(desk, hr, POLICIES, terms(annual))
    branch_id = str(desk.workforce.records.branch_id)
    own = await created(desk, hr, POLICIES, terms(annual, branch_id=branch_id))
    assert own["branch"]["id"] == branch_id
    theirs = terms(annual, branch_id=str(elsewhere.records.branch_id))
    refused = await desk.post(POLICIES, hr, theirs)
    assert field_errors(refused) == {("branch_id", "invalid_reference")}


async def test_two_policies_never_share_a_day(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()
    await created(desk, hr, POLICIES, terms(annual, starts_on="2027-07-01"))
    for days in (
        {},  # For good, into the one that follows.
        {"starts_on": "2027-07-01"},
        {"starts_on": "2027-06-01", "ends_on": "2027-07-01"},
    ):
        refused = await desk.post(POLICIES, hr, terms(annual, **days))
        assert error_code(refused) == (409, "leave.policy_overlap"), days
    before = await created(desk, hr, POLICIES, terms(annual, ends_on="2027-06-30"))
    refused = await changed(desk, hr, before["id"], ends_on="2027-07-01")
    assert error_code(refused) == (409, "leave.policy_overlap")
    # Nothing of it stayed.
    assert (await desk.get(f"{POLICIES}/{before['id']}", hr))["ends_on"] == "2027-06-30"


@pytest.mark.parametrize(
    ("changes", "errors"),
    [
        ({"accrual": None}, {("accrual", "required")}),
        ({"steps": []}, {("steps", "required")}),
        (
            {"steps": [{"after_months": 1, "days": "1"}]},
            {("steps.0.after_months", "out_of_range")},
        ),
        (
            {"steps": [{"after_months": 0, "days": "1"}, {"after_months": 0, "days": "2"}]},
            {("steps.1.after_months", "out_of_range")},
        ),
        ({"notice_days": 1, "backdated_days": 1}, {("backdated_days", "out_of_range")}),
        ({"starts_on": "2026-12-31"}, {("starts_on", "out_of_range")}),
        ({"ends_on": "2026-12-31"}, {("ends_on", "out_of_range")}),
        ({"leave_type_id": str(uuid.uuid7())}, {("leave_type_id", "invalid_reference")}),
    ],
)
async def test_what_a_policy_cannot_be(
    desk: Desk, hr: Caller, changes: dict[str, Any], errors: set[tuple[str, str]]
) -> None:
    annual = await desk.leave_type()
    refused = await desk.post(POLICIES, hr, terms(annual) | changes)
    assert field_errors(refused) == errors


async def test_a_type_without_a_balance_gets_no_days(desk: Desk, hr: Caller) -> None:
    unpaid = await desk.leave_type(has_balance=False)
    refused = await desk.post(
        POLICIES, hr, terms(unpaid, carryover_max_days="1", carryover_expires_after_months=1)
    )
    names = ("accrual", "steps", "carryover_max_days", "carryover_expires_after_months")
    assert field_errors(refused) == {(name, "invalid_choice") for name in names}
    await created(desk, hr, POLICIES, terms(unpaid, accrual=None, steps=[], notice_days=2))


async def test_a_policy_of_this_year_can_still_change(
    desk: Desk, hr: Caller, person: Person
) -> None:
    """The balances follow, forwards and backwards."""
    annual = await desk.annual(12)
    [policy] = (await desk.get(POLICIES, hr))["items"]
    steps = [{"after_months": 0, "days": "20"}]
    response = await changed(desk, hr, policy["id"], steps=steps, max_days_per_request="5")
    assert response.status_code == 200, response.text
    read = response.json()
    assert (read["steps"][0]["days"], read["max_days_per_request"]) == ("20.00", "5.00")
    assert read["version"] == policy["version"] + 1
    await desk.settle()
    assert (await desk.figures(person, annual))["granted"] == "20.00"
    stale = await desk.client.patch(
        f"{POLICIES}/{policy['id']}", headers=hr.headers, json={"version": policy["version"]}
    )
    assert error_code(stale) == (409, "version_conflict")
    gone = await desk.client.delete(f"{POLICIES}/{policy['id']}", headers=hr.headers)
    assert gone.status_code == 204
    await desk.settle()
    ledger = await desk.ledger(person, annual)
    assert sum(days for _, days in ledger["accrual"]) == 0
    assert (await desk.get(OWN_BALANCES, person))["balances"] == []


async def test_new_steps_alone_are_a_new_version(desk: Desk, hr: Caller) -> None:
    """Whoever read the policy before them doesn't overwrite them unseen."""
    await desk.annual(12)
    [policy] = (await desk.get(POLICIES, hr))["items"]
    steps = [{"after_months": 0, "days": "20"}]
    response = await changed(desk, hr, policy["id"], steps=steps)
    assert response.status_code == 200, response.text
    assert response.json()["version"] == policy["version"] + 1


async def test_what_past_balances_were_counted_by_stays(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()
    old = await desk.policy(annual, starts_on=LAST_YEAR)
    in_use = (409, "leave.policy_in_use")
    for change in (
        {"notice_days": 1},
        {"steps": [{"after_months": 0, "days": "1"}]},
        {"ends_on": "2026-12-30"},
        {"starts_on": str(NEW_YEAR)},
    ):
        assert error_code(await changed(desk, hr, old, **change)) == in_use, change
    gone = await desk.client.delete(f"{POLICIES}/{old}", headers=hr.headers)
    assert error_code(gone) == in_use
    # Until the end of the year that is over, at the earliest.
    ended = await changed(desk, hr, old, ends_on="2026-12-31")
    assert (ended.status_code, ended.json()["ends_on"]) == (200, "2026-12-31")
    await created(desk, hr, POLICIES, terms(annual))


async def test_one_that_ended_in_a_past_year_stays_ended(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()
    old = await desk.policy(annual, starts_on=LAST_YEAR, ends_on=date(2026, 6, 30))
    refused = await changed(desk, hr, old, ends_on=None)
    assert error_code(refused) == (409, "leave.policy_in_use")


async def test_every_change_of_the_rules_has_the_balances_follow(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()

    async def due() -> int:
        events = select(func.count()).where(OutboxEvent.event_type == "leave.balance.due")
        return (await desk.workforce.session.execute(events)).scalar_one()

    policy = await created(desk, hr, POLICIES, terms(annual))
    assert await due() == 1
    await changed(desk, hr, policy["id"], notice_days=1)
    assert await due() == 2
    await desk.client.delete(f"{POLICIES}/{policy['id']}", headers=hr.headers)
    assert await due() == 3


# The leave year


async def test_the_leave_year_begins_in_the_month_that_is_set(desk: Desk, hr: Caller) -> None:
    read = await desk.get(SETTINGS, hr)
    assert read == {
        "year_start_month": 1,
        "is_locked": False,
        "current_year": {"starts_on": "2027-01-01", "ends_on": "2027-12-31"},
    }
    for month, year in ((4, ("2026-04-01", "2027-03-31")), (3, ("2027-03-01", "2028-02-29"))):
        body = {"year_start_month": month}
        saved = await desk.client.put(SETTINGS, headers=hr.headers, json=body)
        assert saved.status_code == 200, saved.text
        current = saved.json()["current_year"]
        assert (current["starts_on"], current["ends_on"]) == year
    assert await desk.get(SETTINGS, hr) == saved.json()
    wrong = await desk.client.put(SETTINGS, headers=hr.headers, json={"year_start_month": 13})
    assert field_errors(wrong) == {("year_start_month", "out_of_range")}


async def test_the_leave_year_stays_once_days_were_given(
    desk: Desk, hr: Caller, person: Person
) -> None:
    await desk.annual()
    assert (await desk.get(SETTINGS, hr))["is_locked"] is True
    refused = await desk.client.put(SETTINGS, headers=hr.headers, json={"year_start_month": 7})
    assert error_code(refused) == (409, "leave.year_in_use")
    same = await desk.client.put(SETTINGS, headers=hr.headers, json={"year_start_month": 1})
    assert same.status_code == 200


async def test_policies_begin_with_the_leave_year_at_the_earliest(desk: Desk, hr: Caller) -> None:
    annual = await desk.leave_type()
    await desk.client.put(SETTINGS, headers=hr.headers, json={"year_start_month": 4})
    policy = await created(desk, hr, POLICIES, terms(annual, starts_on="2026-04-01"))
    kept = await desk.workforce.session.get_one(LeavePolicy, uuid.UUID(policy["id"]))
    assert kept.starts_on == date(2026, 4, 1)
    refused = await desk.post(POLICIES, hr, terms(annual, starts_on="2026-03-31"))
    assert field_errors(refused) == {("starts_on", "out_of_range")}
