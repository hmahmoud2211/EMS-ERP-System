"""Who opens what comes with an announcement (D-092, D-111): whoever reads it. Files are rows
without bytes: uploads and downloads are the documents module's, with its tests."""

from datetime import timedelta

from app.modules.communication.tests.support import ANNOUNCEMENTS, ENGLISH, Board
from tests.support.access import Caller
from tests.support.api import field_errors


async def test_whoever_reads_it_opens_its_files(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    department = await board.agenda.staff.department()
    theirs = await board.reader(department)
    paper = await board.upload(publisher)
    draft = await board.drafted(publisher, department_id=department, file_ids=[paper])
    assert [each["id"] for each in draft["files"]] == [paper]
    assert await board.opens(publisher, paper)
    assert not await board.opens(theirs, paper)
    told = await board.done(publisher, draft, "publish")
    assert await board.opens(theirs, paper)
    assert not await board.opens(reader, paper)
    page = await board.get(f"{ANNOUNCEMENTS}/{told['id']}", theirs)
    assert [each["id"] for each in page["files"]] == [paper]
    await board.done(publisher, told, "withdraw")
    assert not await board.opens(theirs, paper)


async def test_nobody_opens_them_without_the_permission_to_read(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    paper = await board.upload(publisher)
    await board.published(publisher, file_ids=[paper])
    assert await board.opens(reader, paper)
    assert not await board.opens(await board.agenda.person(), paper)


async def test_a_change_replaces_the_files(board: Board, publisher: Caller, reader: Caller) -> None:
    first, second = [await board.upload(publisher) for _ in range(2)]
    told = await board.published(publisher, file_ids=[first])
    untouched = (await board.changed(publisher, told, body_en="Corrected")).json()
    assert [each["id"] for each in untouched["files"]] == [first]
    board.now += timedelta(minutes=1)
    changed = (await board.changed(publisher, untouched, file_ids=[second])).json()
    assert [each["id"] for each in changed["files"]] == [second]
    assert changed["version"] > untouched["version"]
    assert not await board.opens(reader, first)
    assert await board.opens(reader, second)


async def test_only_one_s_own_uploads_for_it_come_with_it(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    theirs = await board.upload(reader)
    other = await board.upload(publisher, "approvals.attachment")
    for file_id in (theirs, other):
        refused = await board.post(ANNOUNCEMENTS, publisher, ENGLISH | {"file_ids": [file_id]})
        assert field_errors(refused) == {("file_ids", "invalid_reference")}
