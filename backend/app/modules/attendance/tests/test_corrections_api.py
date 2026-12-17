"""Corrections of a day, over the API, with the real approval engine (D-104).

Everybody works 08:00 to 16:00 in Cairo, Sunday to Thursday. It is the Wednesday, 10:00."""

import uuid
from typing import Any, Final

import httpx
import pytest

from app.modules.approvals.tests.support import Person, approval_of
from app.modules.attendance.permissions import VIEW
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import CORRECTIONS, Timeclock, stay
from app.shared.registries import get_registry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.http import app_of

OWN: Final = "/api/v1/me/attendance-corrections"


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(-60))
    return person


@pytest.fixture
async def approver(timeclock: Timeclock) -> Person:
    approver = await timeclock.workforce.person()
    await timeclock.approved_by(approver)
    timeclock.now = at("3 10:00")
    return approver


def asking(number: int = 0, *stays: dict[str, Any], **values: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"work_date": str(day(number)), "reason": "Synthetic reason"}
    return body | {"stays": list(stays)} | values


WHOLE: Final = stay("0 08:00", "0 16:00")


async def asked(timeclock: Timeclock, person: Person, body: dict[str, Any]) -> dict[str, Any]:
    response = await timeclock.post(CORRECTIONS, person, body)
    assert response.status_code == 201, response.text
    correction: dict[str, Any] = response.json()
    assert response.headers["Location"].endswith(f"{CORRECTIONS}/{correction['id']}")
    return correction


async def act(
    timeclock: Timeclock, person: Person, correction: dict[str, Any], action: str, **body: Any
) -> httpx.Response:
    url = f"{CORRECTIONS}/{correction['id']}/actions/{action}"
    return await timeclock.post(url, person, {"version": correction["version"]} | body)


async def read(
    timeclock: Timeclock, caller: Caller | Person, correction: dict[str, Any]
) -> httpx.Response:
    caller = timeclock.caller(caller) if isinstance(caller, Person) else caller
    url = f"{CORRECTIONS}/{correction['id']}"
    return await timeclock.client.get(url, headers=caller.headers)


async def test_an_approved_correction_takes_the_place_of_the_day(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await timeclock.checked(person, "0 08:40")
    timeclock.now = at("3 10:00")
    plant = await timeclock.workforce.location(code="PLANT")
    wanted = stay("0 08:00", "0 16:00", work_mode="site", business_location_id=str(plant))
    correction = await asked(timeclock, person, asking(0, wanted))
    assert correction["number"] == "COR-2027-00001"
    assert (correction["status"], correction["origin"]) == ("in_review", "request")
    assert (correction["decided_at"], correction["approval"]["status"]) == (None, "in_review")
    [asked_for] = correction["stays"]
    assert (asked_for["check_in_at"], asked_for["check_out_at"]) == (
        "2027-03-07T06:00:00Z",
        "2027-03-07T14:00:00Z",
    )
    assert asked_for["business_location"]["code"] == "PLANT"
    # Nothing has changed yet, and the approver sees what there is.
    assert correction["day"]["attendance"]["stays"][0]["check_in_at"] == "2027-03-07T06:40:00Z"
    assert correction["replaced_stays"] == []
    seen = await read(timeclock, approver, correction)
    assert seen.json() == correction

    decided = await timeclock.decide(approver)
    assert decided.status_code == 200, decided.text
    after = (await read(timeclock, person, correction)).json()
    assert (after["status"], after["approval"]["status"]) == ("approved", "approved")
    assert after["decided_at"] is not None
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)
    [now] = after["day"]["attendance"]["stays"]
    assert (now["check_in_method"], now["check_out_method"]) == ("manual", "manual")
    assert (now["work_mode"], now["business_location"]["code"]) == ("site", "PLANT")
    [before] = after["replaced_stays"]
    assert (before["check_in_at"], before["check_in_method"]) == ("2027-03-07T06:40:00Z", "mobile")
    replaced, kept = sorted(await timeclock.stays(person), key=lambda each: each.id)
    assert (str(replaced.replaced_by_id), replaced.correction_id) == (correction["id"], None)
    assert (kept.replaced_by_id, str(kept.correction_id)) == (None, correction["id"])


async def test_a_day_nothing_was_recorded_of(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await asked(
        timeclock, person, asking(1, stay("1 08:00", "1 12:00"), stay("1 13:00", "1 17:00"))
    )
    assert (await timeclock.decide(approver)).status_code == 200
    assert await timeclock.came_to(person, 1) == ("present", 480, 0, 0, 0)
    record = await timeclock.record(person, 1)
    assert record.closed_at is not None
    assert record.plan_source == "schedule"


async def test_they_were_not_there(timeclock: Timeclock, person: Person, approver: Person) -> None:
    await timeclock.checked(person, "0 08:00", "0 16:00")
    timeclock.now = at("3 10:00")
    await asked(timeclock, person, asking(0))
    await timeclock.decide(approver)
    assert await timeclock.came_to(person) == ("absent", 0, 0, 0, 0)


async def test_after_a_correction_the_day_goes_on_from_it(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    """A check-out that still arrives has nothing to check out of."""
    await timeclock.checked(person, "1 08:00")
    timeclock.now = at("2 05:00")
    await asked(timeclock, person, asking(1, stay("1 08:00", "1 16:00")))
    await timeclock.decide(approver)
    late = await timeclock.check(person, "out", occurred_at=at("1 17:00").isoformat())
    assert error_code(late) == (409, "attendance.not_checked_in")
    before = await timeclock.check(person, "in", occurred_at=at("1 15:00").isoformat())
    assert error_code(before) == (409, "attendance.out_of_order")


async def test_a_rejected_or_cancelled_one_changes_nothing(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await timeclock.checked(person, "0 08:30", "0 16:00")
    timeclock.now = at("3 10:00")
    correction = await asked(timeclock, person, asking(0, WHOLE))
    await timeclock.decide(approver, "reject")
    rejected = (await read(timeclock, person, correction)).json()
    assert (rejected["status"], rejected["decided_at"] is not None) == ("rejected", True)
    # Another one may follow.
    correction = await asked(timeclock, person, asking(0, WHOLE))
    assert correction["number"] == "COR-2027-00002"
    cancelled = await act(timeclock, person, correction, "cancel", comment="Synthetic")
    assert cancelled.json()["status"] == "cancelled"
    assert (await timeclock.came_to(person))[2] == 30
    for action, body in (("cancel", {}), ("resubmit", {"stays": [], "reason": "Again"})):
        refused = await act(timeclock, person, cancelled.json(), action, **body)
        assert error_code(refused) == (409, "invalid_state_transition")


async def test_one_that_is_returned(timeclock: Timeclock, person: Person, approver: Person) -> None:
    correction = await asked(timeclock, person, asking(0, stay("0 08:00", "0 18:00")))
    early = await act(timeclock, person, correction, "resubmit", stays=[WHOLE], reason="Again")
    assert error_code(early) == (409, "invalid_state_transition")
    await timeclock.decide(approver, "return")
    returned = (await read(timeclock, person, correction)).json()
    assert (returned["status"], returned["decided_at"]) == ("returned", None)
    # Whoever was asked about it may still read it.
    assert (await read(timeclock, approver, correction)).status_code == 200
    stale = await act(timeclock, person, correction, "resubmit", stays=[WHOLE], reason="Again")
    assert error_code(stale) == (409, "version_conflict")
    again = await act(
        timeclock,
        person,
        returned,
        "resubmit",
        stays=[WHOLE, stay("0 18:00", "0 19:00")],
        reason="Better",
    )
    body = again.json()
    assert (body["status"], body["reason"], len(body["stays"])) == ("in_review", "Better", 2)
    assert (body["number"], body["work_date"]) == (correction["number"], str(day(0)))
    await timeclock.decide(approver)
    assert await timeclock.came_to(person) == ("present", 540, 0, 0, 60)


async def test_what_is_sent_again_is_checked_again(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    correction = await asked(timeclock, person, asking(0, WHOLE))
    await timeclock.decide(approver, "return")
    returned = (await read(timeclock, person, correction)).json()
    await timeclock.checked(person, "1 01:00", "1 02:00")
    timeclock.now = at("3 10:00")
    for wrong, code in (
        (stay("0 16:00", "0 08:00"), (422, "validation_error")),
        (stay("0 20:00", "1 01:30"), (409, "attendance.stays_overlap")),
    ):
        refused = await act(timeclock, person, returned, "resubmit", stays=[wrong], reason="Again")
        assert error_code(refused) == code
    assert (await read(timeclock, person, correction)).json() == returned


async def test_without_a_step_that_applies_it_counts_at_once(
    timeclock: Timeclock, person: Person
) -> None:
    timeclock.now = at("3 10:00")
    await timeclock.approved_by()
    correction = await asked(timeclock, person, asking(0, WHOLE))
    assert correction["status"] == "approved"
    assert await timeclock.came_to(person) == ("present", 480, 0, 0, 0)


async def test_the_workflow_knows_how_long_ago_it_was(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    correction = await asked(timeclock, person, asking(-4, stay("-4 08:00", "-4 16:00")))
    approval = await approval_of(timeclock.workforce.session, uuid.UUID(correction["id"]))
    assert approval.facts["days_ago"] == "7"
    assert (approval.reference, approval.requester_user_id) == (
        correction["number"],
        person.user_id,
    )


async def test_only_a_day_that_is_over(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    """The next check-out would change it."""
    await timeclock.checked(person, "3 08:00", "3 09:00")
    for number, moment in ((3, "3 23:00"), (2, "3 03:59")):
        timeclock.now = at(moment)
        body = asking(number, stay(f"{number} 08:00", f"{number} 16:00"))
        refused = await timeclock.post(CORRECTIONS, person, body)
        assert error_code(refused) == (409, "attendance.day_still_open")
    timeclock.now = at("3 04:00")
    await asked(timeclock, person, asking(2, stay("2 08:00", "2 16:00")))


async def test_not_longer_ago_than_the_organization_allows(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    for number in (-29, 4):
        refused = await timeclock.post(CORRECTIONS, person, asking(number))
        assert error_code(refused) == (422, "validation_error")
        [detail] = refused.json()["error"]["details"]
        assert (detail["field"], detail["code"]) == ("work_date", "out_of_range")
        assert detail["params"] == {"min": str(day(-28)), "max": str(day(3))}
    await asked(timeclock, person, asking(-28, stay("-28 08:00", "-28 16:00")))
    await timeclock.settings(correction_days=2)
    assert field_errors(await timeclock.post(CORRECTIONS, person, asking(0))) == {
        ("work_date", "out_of_range")
    }
    await asked(timeclock, person, asking(1))


async def test_a_day_they_were_not_employed(timeclock: Timeclock, approver: Person) -> None:
    person = await timeclock.workforce.person()
    await timeclock.settings(correction_days=366)
    timeclock.now = at("-420 10:00")
    refused = await timeclock.post(CORRECTIONS, person, asking(-430))
    assert error_code(refused) == (409, "attendance.not_employed")


@pytest.mark.parametrize(
    ("stays", "errors"),
    [
        # Out of order, and one over another.
        ([stay("0 16:00", "0 08:00")], {("stays.0.check_out_at", "out_of_range")}),
        ([stay("0 08:00", "0 08:00")], {("stays.0.check_out_at", "out_of_range")}),
        (
            [stay("0 12:00", "0 16:00"), stay("0 08:00", "0 11:00")],
            {("stays.1.check_in_at", "out_of_range")},
        ),
        (
            [stay("0 08:00", "0 12:00"), stay("0 11:59", "0 16:00")],
            {("stays.1.check_in_at", "out_of_range")},
        ),
        # Another day's.
        ([stay("-1 23:59", "0 16:00")], {("stays.0.check_in_at", "out_of_range")}),
        ([stay("1 04:01", "1 05:00")], {("stays.0.check_in_at", "out_of_range")}),
        ([stay("0 08:00", "1 04:01")], {("stays.0.check_out_at", "out_of_range")}),
        (
            [
                stay(
                    "0 08:00", "0 16:00", work_mode="remote", business_location_id=str(uuid.uuid7())
                )
            ],
            {("stays.0.business_location_id", "invalid_choice")},
        ),
        (
            [WHOLE, stay("0 17:00", "0 18:00", business_location_id=str(uuid.uuid7()))],
            {("stays.1.business_location_id", "invalid_reference")},
        ),
        ([stay("0 08:00", "0 16:00", work_mode="moon")], {("stays.0.work_mode", "invalid_choice")}),
        ([WHOLE] * 11, {("stays", "too_long")}),
    ],
)
async def test_the_times_belong_to_the_day(
    timeclock: Timeclock,
    person: Person,
    approver: Person,
    stays: list[dict[str, Any]],
    errors: set[tuple[str, str]],
) -> None:
    refused = await timeclock.post(CORRECTIONS, person, asking(0, *stays))
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == errors


async def test_nothing_that_has_not_happened(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    timeclock.now = at("1 05:00")
    body = asking(0, stay("0 20:00", "1 05:01"))
    assert field_errors(await timeclock.post(CORRECTIONS, person, body)) == {
        ("stays.0.check_out_at", "out_of_range")
    }
    await asked(timeclock, person, asking(0, stay("0 20:00", "1 05:00")))


async def test_nobody_is_on_two_days_at_once(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await timeclock.checked(person, "1 02:00", "1 16:00")
    timeclock.now = at("3 10:00")
    refused = await timeclock.post(CORRECTIONS, person, asking(0, stay("0 20:00", "1 02:01")))
    assert error_code(refused) == (409, "attendance.stays_overlap")
    correction = await asked(timeclock, person, asking(0, stay("0 20:00", "1 02:00")))
    await timeclock.decide(approver)
    assert (await read(timeclock, person, correction)).json()["status"] == "approved"


async def test_another_day_may_have_changed_before_the_approval(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    """The approver hears of it, and sends it back."""
    correction = await asked(timeclock, person, asking(0, stay("0 20:00", "1 03:00")))
    timeclock.now = at("3 10:00")
    await timeclock.check(person, "in", occurred_at=at("1 02:00").isoformat())
    await timeclock.check(person, "out", occurred_at=at("1 09:00").isoformat())
    refused = await timeclock.decide(approver)
    assert error_code(refused) == (409, "attendance.stays_overlap")
    assert (await read(timeclock, person, correction)).json()["status"] == "in_review"
    assert (await timeclock.decide(approver, "return")).status_code == 200


async def test_one_request_for_a_day_at_a_time(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    await asked(timeclock, person, asking(0, WHOLE))
    refused = await timeclock.post(CORRECTIONS, person, asking(0, WHOLE))
    assert error_code(refused) == (409, "attendance.request_open")
    await timeclock.decide(approver, "return")
    refused = await timeclock.post(CORRECTIONS, person, asking(0, WHOLE))
    assert error_code(refused) == (409, "attendance.request_open")
    await asked(timeclock, person, asking(1))


async def test_without_anybody_to_decide(timeclock: Timeclock, person: Person) -> None:
    timeclock.now = at("3 10:00")
    refused = await timeclock.post(CORRECTIONS, person, asking(0, WHOLE))
    assert error_code(refused) == (409, "attendance.approval_unavailable")
    await timeclock.approved_by(person)
    registry = get_registry(app_of(timeclock.client))
    flag = FeatureFlagDefinition("module.approvals", default=False)
    registry.feature_flags[flag.key] = flag
    refused = await timeclock.post(CORRECTIONS, person, asking(0, WHOLE))
    assert error_code(refused) == (409, "attendance.approval_unavailable")


async def test_several_request_types_need_one_to_be_chosen(
    timeclock: Timeclock, person: Person, approver: Person
) -> None:
    other = await timeclock.approved_by(approver)
    for chosen, code in ((None, "required"), (str(uuid.uuid7()), "invalid_reference")):
        refused = await timeclock.post(
            CORRECTIONS, person, asking(0, WHOLE, request_type_id=chosen)
        )
        assert field_errors(refused) == {("request_type_id", code)}
    correction = await asked(timeclock, person, asking(0, WHOLE, request_type_id=str(other)))
    approval = await approval_of(timeclock.workforce.session, uuid.UUID(correction["id"]))
    assert approval.request_type_id == other


async def test_who_may_read_one(
    timeclock: Timeclock, person: Person, approver: Person, workforce: Workforce
) -> None:
    correction = await asked(timeclock, person, asking(0, WHOLE))
    colleague, manager, other_manager = await workforce.people(3)
    reach = Reach(employee_ids=frozenset({person.employee_id}))
    sees = workforce.caller(manager, VIEW, scope=DataScope.TEAM, reach=reach)
    nobody = Reach(employee_ids=frozenset({colleague.employee_id}))
    sees_others = workforce.caller(other_manager, VIEW, scope=DataScope.TEAM, reach=nobody)
    assert (await read(timeclock, sees, correction)).status_code == 200
    for caller in (colleague, sees_others):
        assert error_code(await read(timeclock, caller, correction)) == (404, "not_found")
    for reader in (manager, approver):
        refused = await act(timeclock, reader, correction, "cancel")
        assert error_code(refused) == (403, "permission_denied")
    refused = await act(timeclock, colleague, correction, "cancel")
    assert error_code(refused) == (404, "not_found")


async def test_the_lists(
    timeclock: Timeclock, person: Person, approver: Person, workforce: Workforce
) -> None:
    colleague = await workforce.person()
    mine = [await asked(timeclock, person, asking(number)) for number in (0, 2, 1)]
    theirs = await asked(timeclock, colleague, asking(1))
    await timeclock.decide(approver)

    async def listed(url: str, caller: Caller, **params: str) -> list[str]:
        response = await timeclock.client.get(url, headers=caller.headers, params=params)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]

    own = timeclock.caller(person)
    assert await listed(OWN, own) == [mine[1]["id"], mine[2]["id"], mine[0]["id"]]
    hr = workforce.caller(await workforce.person(), VIEW)
    assert len(await listed(CORRECTIONS, hr)) == 4
    assert await listed(CORRECTIONS, hr, status="approved") == [theirs["id"]]
    assert await listed(CORRECTIONS, hr, employee_id=str(colleague.employee_id)) == [theirs["id"]]
    assert await listed(CORRECTIONS, hr, q=mine[0]["number"]) == [mine[0]["id"]]
    for word in ("full_name_en", "employee_code"):
        assert await listed(CORRECTIONS, hr, q=theirs["employee"][word]) == [theirs["id"]]
    assert await listed(CORRECTIONS, hr, origin="entry") == []
    assert await listed(OWN, own, work_date__gte=str(day(2))) == [mine[1]["id"]]
    response = await timeclock.client.get(CORRECTIONS, headers=own.headers)
    assert error_code(response) == (403, "permission_denied")
