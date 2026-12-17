"""Who is told what (PERMISSIONS §3, D-111): whoever it is for, while it is shown."""

from datetime import timedelta
from typing import Any

import pytest

from app.modules.calendar.tests.support import Agenda
from app.modules.communication.permissions import VIEW
from app.modules.communication.tests.support import ANNOUNCEMENTS, ARABIC, Board
from app.modules.employees.tests.api import set_status
from app.shared.services.scope import DataScope
from tests.support.access import Caller


async def test_one_for_the_organization_is_everybodys(
    board: Board, publisher: Caller, reader: Caller, elsewhere: Agenda
) -> None:
    told = await board.published(publisher)
    other = await board.reader(await board.agenda.staff.department())
    assert await board.sees(reader, told)
    assert await board.sees(other, told)
    stranger = elsewhere.caller(await elsewhere.person(), VIEW, scope=DataScope.ALL)
    assert not await board.sees(stranger, told)


async def test_one_for_a_department_is_for_those_under_it_too(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    department = await board.agenda.staff.department()
    under = await board.agenda.staff.department(department)
    beside = await board.agenda.staff.department()
    told = await board.published(publisher, department_id=department)
    for of, may in ((department, True), (under, True), (beside, False)):
        assert await board.sees(await board.reader(of), told) is may
    assert not await board.sees(reader, told)  # Of the department above it.


async def test_a_draft_and_a_withdrawn_one_are_nobodys(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    draft = await board.drafted(publisher)
    assert not await board.sees(reader, draft)
    told = await board.done(publisher, draft, "publish")
    assert await board.sees(reader, told)
    page = await board.get(f"{ANNOUNCEMENTS}/{told['id']}", reader)
    assert page["can_manage"] is False
    over = await board.done(publisher, told, "withdraw")
    assert not await board.sees(reader, over)
    assert await board.sees(publisher, over)  # Whoever may write it still does.


async def test_it_is_shown_through_its_last_day(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    told = await board.published(publisher, expires_on="2027-03-13")
    # 23:00 in Cairo on that day, and an hour later.
    board.now = board.now.replace(hour=21) + timedelta(days=2)
    assert await board.sees(reader, told)
    board.now += timedelta(hours=1)
    assert not await board.sees(reader, told)


async def test_somebody_without_a_department_is_told_what_everybody_is(
    board: Board, publisher: Caller
) -> None:
    """Such as whoever only runs the system, or has left and keeps an account for a while."""
    person = await board.agenda.person()
    caller = board.agenda.caller(person, VIEW)
    for_all = await board.published(publisher)
    for_some = await board.published(publisher, department_id=board.department_id)
    assert await board.sees(caller, for_some)
    await set_status(board.agenda.session, person.employee_id, "left", left_on=board.now.date())
    assert await board.sees(caller, for_all)
    assert not await board.sees(caller, for_some)


@pytest.mark.parametrize("scope", [DataScope.OWN, DataScope.DEPARTMENT])
async def test_the_audience_decides_whatever_the_grants_scope(
    board: Board, publisher: Caller, scope: DataScope
) -> None:
    person = await board.agenda.person()
    caller = board.agenda.caller(person, VIEW, scope=scope)
    assert await board.sees(caller, await board.published(publisher))


async def test_the_list_is_newest_first_and_searched(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    first = await board.published(publisher, title_en="Synthetic picnic", expires_on="2027-04-01")
    board.now += timedelta(hours=1)
    second = await board.published(publisher, **ARABIC, department_id=board.department_id)

    async def found(**params: Any) -> list[str]:
        items = (await board.get(ANNOUNCEMENTS, reader, **params))["items"]
        return [each["id"] for each in items]

    assert await found() == [second["id"], first["id"]]
    assert await found(q="PICNIC") == [first["id"]]
    assert await found(q="تجريبي") == [second["id"]]
    assert await found(department_id=str(board.department_id)) == [second["id"]]
    [listed, _] = (await board.get(ANNOUNCEMENTS, reader))["items"]
    assert "body_en" not in listed
    assert listed["department"]["id"] == str(board.department_id)
