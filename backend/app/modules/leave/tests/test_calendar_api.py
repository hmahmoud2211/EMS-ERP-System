"""Who is away, and when (D-107): never what for. It is a Sunday in March."""

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import day
from app.modules.leave.permissions import CALENDAR_VIEW, VIEW
from app.modules.leave.tests.desk import CALENDAR, Desk, asking
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def within(first: int, last: int) -> dict[str, str]:
    return {"start_date": str(day(first)), "end_date": str(day(last))}


async def test_the_calendar_says_who_is_away_and_not_why(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.leave_type(allows_half_days=True)
    await desk.policy(annual)
    await desk.settle()
    away = await desk.approved(person, approver, asking(annual, 7, 9, reason="Synthetic reason"))
    colleague = await desk.person()
    asked = await desk.asked(colleague, asking(annual, 8, ends_midday=True))
    reader = desk.workforce.caller(await desk.workforce.person(), CALENDAR_VIEW)
    entries = (await desk.get(CALENDAR, reader, **within(9, 12)))["items"]
    [entry] = entries
    assert set(entry) == {
        "id",
        "employee",
        "starts_on",
        "ends_on",
        "starts_midday",
        "ends_midday",
        "status",
    }
    assert (entry["id"], entry["status"]) == (away["id"], "approved")
    assert entry["employee"]["id"] == str(person.employee_id)
    both = (await desk.get(CALENDAR, reader, **within(0, 8)))["items"]
    assert [(each["id"], each["status"], each["ends_midday"]) for each in both] == [
        (away["id"], "approved", False),
        (asked["id"], "in_review", True),
    ]
    one = await desk.get(CALENDAR, reader, employee_id=str(colleague.employee_id), **within(0, 8))
    assert [each["id"] for each in one["items"]] == [asked["id"]]


async def test_leave_that_will_not_be_taken_is_not_in_it(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    annual = await desk.annual()
    await desk.asked(person, asking(annual, 7))
    for action in ("return", "reject"):
        if action == "reject":
            [own] = (await desk.get("/api/v1/me/leave-requests", person))["items"]
            await desk.act(person, own, "resubmit", **asking(annual, 7))
        await desk.decide(approver, action)
        assert (await desk.get(CALENDAR, hr, **within(0, 30)))["items"] == []


async def test_the_calendar_shows_those_in_reach(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual, colleague = await desk.annual(), await desk.person()
    for each in (person, colleague):
        await desk.approved(each, approver, asking(annual, 7))
    reach = Reach(employee_ids=frozenset({colleague.employee_id}))
    reader = desk.workforce.caller(
        await desk.workforce.person(), CALENDAR_VIEW, scope=DataScope.TEAM, reach=reach
    )
    [seen] = (await desk.get(CALENDAR, reader, **within(0, 30)))["items"]
    assert seen["employee"]["id"] == str(colleague.employee_id)
    viewer = desk.workforce.caller(await desk.workforce.person(), VIEW)
    denied = await desk.client.get(CALENDAR, headers=viewer.headers, params=within(0, 30))
    assert error_code(denied) == (403, "permission_denied")


async def test_a_quarter_at_a_time(desk: Desk, hr: Caller) -> None:
    for params, field in ((within(0, 92), "end_date"), (within(3, 2), "end_date")):
        refused = await desk.client.get(CALENDAR, headers=hr.headers, params=params)
        assert {name for name, _ in field_errors(refused)} == {field}
    assert (await desk.get(CALENDAR, hr, **within(0, 91)))["items"] == []
