"""Who sent the sheet of a week, and who didn't (D-109). It is a Thursday in March, in a week that
began on Sunday."""

import uuid
from typing import Any

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import day
from app.modules.employees.models import Employee
from app.modules.employees.tests.api import set_status
from app.modules.timesheets.tests.support import BOARD, Office, worked
from tests.support.access import Caller
from tests.support.api import field_errors


async def board(
    office: Office, caller: Caller, number: int = 0, **params: Any
) -> dict[str, dict[str, Any] | None]:
    """By employee: their sheet of the week that `day(number)` is in."""
    read = await office.get(BOARD, caller, date=str(day(number)), **params)
    return {each["employee"]["id"]: each["timesheet"] for each in read["items"]}


async def test_the_board_shows_who_sent_a_week(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    """A draft isn't anybody else's business: its employee just hasn't sent one."""
    colleague = await office.person()
    await office.saved(colleague, worked(activity))
    sheet = await office.sent(person, worked(activity, 0), worked(activity, 1, 60))
    seen = await board(office, hr, 6)
    assert seen[str(person.employee_id)] == {
        "id": sheet["id"],
        "number": sheet["number"],
        "status": "in_review",
        "minutes": 540,
    }
    assert seen[str(colleague.employee_id)] is None
    assert str(approver.employee_id) in seen
    assert set((await board(office, hr, 7)).values()) == {None}


async def test_the_board_of_those_whose_sheet_is_missing(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    drafting, returned = await office.person(), await office.person()
    await office.saved(drafting, worked(activity))
    await office.sent(person, worked(activity))
    await office.sent(returned, worked(activity))
    await office.decide(approver, "return")
    everybody, missing = await board(office, hr), await board(office, hr, missing="true")
    assert set(missing) == set(everybody) - {str(person.employee_id), str(returned.employee_id)}
    assert str(drafting.employee_id) in missing
    assert set(missing.values()) == {None}
    # Last week nobody sent any.
    assert set(await board(office, hr, -7, missing="true")) == set(everybody)


async def test_a_returned_sheet_may_have_been_emptied(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    sheet = await office.sent(person, worked(activity))
    await office.decide(approver, "return")
    sheet = await office.read(person, sheet)
    await office.saved(person, version=sheet["version"])
    of_them = (await board(office, hr))[str(person.employee_id)]
    assert of_them is not None
    assert (of_them["status"], of_them["minutes"]) == ("returned", 0)


async def test_the_board_lists_those_employed_that_week(office: Office, hr: Caller) -> None:
    session = office.agenda.session
    left_before, left_then, joined_then, joined_after = [await office.person() for _ in range(4)]
    await set_status(session, left_before.employee_id, "left", left_on=day(-1))
    await set_status(session, left_then.employee_id, "left", left_on=day(0))
    for each, joined_on in ((joined_then, day(6)), (joined_after, day(7))):
        (await session.get_one(Employee, each.employee_id)).joined_on = joined_on
    await session.commit()
    seen = set(await board(office, hr, 3))
    assert {str(left_then.employee_id), str(joined_then.employee_id)} <= seen
    assert not {str(left_before.employee_id), str(joined_after.employee_id)} & seen


async def test_the_board_needs_a_day_and_searches_by_employee(office: Office, hr: Caller) -> None:
    refused = await office.client.get(BOARD, headers=hr.headers)
    assert {name for name, _ in field_errors(refused)} == {"date"}
    session = office.agenda.session
    person = await office.person()
    code = (await session.get_one(Employee, person.employee_id)).employee_code
    assert set(await board(office, hr, q=code)) == {str(person.employee_id)}
