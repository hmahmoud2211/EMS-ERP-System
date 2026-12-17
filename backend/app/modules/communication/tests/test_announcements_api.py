"""Writing, publishing, and withdrawing announcements (D-111)."""

import uuid
from typing import Any

import pytest

from app.modules.communication.tests.support import (
    ANNOUNCEMENTS,
    ARABIC,
    ENGLISH,
    MANAGED,
    Board,
)
from app.modules.organizations.interface import Department, RecordStatus
from app.shared.models.files import FileStatus, StoredFile
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_an_announcement_is_drafted_changed_and_published(
    board: Board, publisher: Caller
) -> None:
    body = ENGLISH | {"department_id": str(board.department_id), "expires_on": "2027-03-31"}
    created = await board.post(ANNOUNCEMENTS, publisher, body)
    assert created.status_code == 201, created.text
    draft = created.json()
    assert created.headers["location"].endswith(f"{ANNOUNCEMENTS}/{draft['id']}")
    assert (draft["status"], draft["published_at"], draft["published_by"]) == ("draft", None, None)
    assert (draft["title_en"], draft["body_en"]) == (ENGLISH["title_en"], ENGLISH["body_en"])
    assert (draft["title_ar"], draft["body_ar"]) == (None, None)
    assert draft["department"]["id"] == str(board.department_id)
    assert (draft["expires_on"], draft["can_manage"]) == ("2027-03-31", True)
    changed = await board.changed(publisher, draft, **ARABIC, department_id=None, expires_on=None)
    assert changed.status_code == 200, changed.text
    after = changed.json()
    assert after["title_ar"] == ARABIC["title_ar"]
    assert after["title_en"] == ENGLISH["title_en"]
    assert (after["department"], after["expires_on"]) == (None, None)
    published = await board.done(publisher, after, "publish")
    assert published["status"] == "published"
    assert published["published_at"] == "2027-03-11T15:00:00Z"
    assert published["published_by"]["id"] == str(publisher.user_id)
    url = f"{ANNOUNCEMENTS}/{draft['id']}"
    assert await board.get(url, publisher) == published


@pytest.mark.parametrize(
    ("written", "missing"),
    [
        ({"expires_on": "2027-03-31"}, {"title_en", "title_ar"}),
        ({"body_en": "Synthetic"}, {"title_en", "title_ar"}),
        ({"title_en": "Synthetic"}, {"body_en"}),
        (ENGLISH | {"title_ar": "خبر"}, {"body_ar"}),
        (ENGLISH | {"body_ar": "خبر"}, {"title_ar"}),
        (ENGLISH | {"title_en": "  "}, {"title_en"}),
    ],
)
async def test_it_is_written_in_one_language_at_least_with_a_title_and_a_body(
    board: Board, publisher: Caller, written: dict[str, Any], missing: set[str]
) -> None:
    refused = await board.post(ANNOUNCEMENTS, publisher, written)
    assert refused.status_code == 422, refused.text
    assert {name for name, _ in field_errors(refused)} == missing


async def test_a_change_leaves_it_complete_too(board: Board, publisher: Caller) -> None:
    draft = await board.drafted(publisher, **ARABIC)
    half = await board.changed(publisher, draft, title_en=None)
    assert field_errors(half) == {("title_en", "required")}
    none = {"title_en": None, "body_en": None, "title_ar": None, "body_ar": None}
    nothing = await board.changed(publisher, draft, **none)
    assert nothing.status_code == 422
    arabic = await board.changed(publisher, draft, title_en=None, body_en=None)
    assert arabic.status_code == 200, arabic.text


async def test_a_change_of_one_that_changed_meanwhile(board: Board, publisher: Caller) -> None:
    draft = await board.drafted(publisher)
    assert (await board.changed(publisher, draft, body_en="Synthetic")).status_code == 200
    for response in (
        await board.changed(publisher, draft, body_en="Other"),
        await board.act(publisher, draft, "publish"),
    ):
        assert error_code(response) == (409, "version_conflict")


async def test_a_published_one_is_corrected_but_not_given_to_others(
    board: Board, publisher: Caller
) -> None:
    """Whoever was told can't be untold, and nobody else is told of it."""
    told = await board.published(publisher)
    moved = await board.changed(publisher, told, department_id=str(board.department_id))
    assert error_code(moved) == (409, "communication.audience_told")
    same = await board.changed(publisher, told, department_id=None, body_en="Corrected")
    assert same.status_code == 200, same.text
    corrected = same.json()
    assert (corrected["body_en"], corrected["status"]) == ("Corrected", "published")
    assert corrected["published_at"] == told["published_at"]


async def test_a_withdrawn_one_is_over(board: Board, publisher: Caller) -> None:
    told = await board.published(publisher)
    withdrawn = await board.done(publisher, told, "withdraw")
    assert withdrawn["status"] == "withdrawn"
    for response in (
        await board.changed(publisher, withdrawn, body_en="Again"),
        await board.act(publisher, withdrawn, "publish"),
        await board.act(publisher, withdrawn, "withdraw"),
    ):
        assert error_code(response) == (409, "invalid_state_transition")


async def test_only_what_was_published_is_withdrawn(board: Board, publisher: Caller) -> None:
    draft = await board.drafted(publisher)
    refused = await board.act(publisher, draft, "withdraw")
    assert error_code(refused) == (409, "invalid_state_transition")
    told = await board.done(publisher, draft, "publish")
    twice = await board.act(publisher, told, "publish")
    assert error_code(twice) == (409, "invalid_state_transition")


async def test_only_a_draft_is_deleted(board: Board, publisher: Caller) -> None:
    file_id = await board.upload(publisher)
    draft, told = await board.drafted(publisher, file_ids=[file_id]), None
    url = f"{ANNOUNCEMENTS}/{draft['id']}"
    deleted = await board.client.delete(url, headers=publisher.headers)
    assert deleted.status_code == 204, deleted.text
    gone = await board.client.get(url, headers=publisher.headers)
    assert error_code(gone) == (404, "not_found")
    file = await board.agenda.session.get_one(
        StoredFile, uuid.UUID(file_id), populate_existing=True
    )
    assert (file.status, file.entity_id) == (FileStatus.RELEASED, None)  # For the cleanup.
    for action in ("publish", "withdraw"):
        told = await board.done(publisher, told or await board.drafted(publisher), action)
        url = f"{ANNOUNCEMENTS}/{told['id']}"
        refused = await board.client.delete(url, headers=publisher.headers)
        assert error_code(refused) == (409, "invalid_state_transition")


async def test_it_is_published_until_its_last_day(board: Board, publisher: Caller) -> None:
    """By the organization's clock: half past ten at night in UTC is the next day in Cairo."""
    over = await board.drafted(publisher, expires_on="2027-03-10")
    refused = await board.act(publisher, over, "publish")
    assert error_code(refused) == (409, "communication.expired")
    last = await board.drafted(publisher, expires_on="2027-03-11")
    board.now = board.now.replace(hour=22, minute=30)
    assert error_code(await board.act(publisher, last, "publish")) == (
        409,
        "communication.expired",
    )
    board.now = board.now.replace(hour=20)
    await board.done(publisher, last, "publish")


async def test_whom_a_department_head_writes_to(board: Board) -> None:
    """Their own department and those under it, and not the organization or another department."""
    agenda = board.agenda
    above = board.department_id
    own = await agenda.staff.department()
    under = await agenda.staff.department(own)
    beside = await agenda.staff.department()
    await agenda.session.commit()
    head = await board.head(own)
    for department_id in (own, under):
        draft = await board.drafted(head, department_id=department_id)
        assert draft["can_manage"] is True
        await board.done(head, draft, "publish")
    for audience in (above, beside, None):
        values = {"department_id": str(audience) if audience else None}
        refused = await board.post(ANNOUNCEMENTS, head, ENGLISH | values)
        assert error_code(refused) == (403, "permission_denied")
        moved = await board.changed(head, await board.drafted(head, department_id=own), **values)
        assert error_code(moved) == (403, "permission_denied")


async def test_what_others_wrote(board: Board, publisher: Caller) -> None:
    """A department head reads what their people are told by others, and changes nothing of it."""
    own = await board.agenda.staff.department()
    await board.agenda.session.commit()
    head = await board.head(own)
    for_everyone = await board.published(publisher)
    read = await board.get(f"{ANNOUNCEMENTS}/{for_everyone['id']}", head)
    assert read["can_manage"] is False
    for response in (
        await board.changed(head, for_everyone, body_en="Mine"),
        await board.act(head, for_everyone, "withdraw"),
        await board.client.delete(f"{ANNOUNCEMENTS}/{for_everyone['id']}", headers=head.headers),
    ):
        assert error_code(response) == (403, "permission_denied")
    unseen = await board.drafted(publisher)
    for response in (
        await board.client.get(f"{ANNOUNCEMENTS}/{unseen['id']}", headers=head.headers),
        await board.act(head, unseen, "publish"),
    ):
        assert error_code(response) == (404, "not_found")
    # One for their own department is theirs as well, whoever wrote it.
    theirs = await board.drafted(publisher, department_id=own)
    assert [each["id"] for each in (await board.get(MANAGED, head))["items"]] == [theirs["id"]]
    assert (await board.done(head, theirs, "publish"))["published_by"]["id"] == str(head.user_id)


async def test_a_department_is_one_of_the_organizations_and_active(
    board: Board, publisher: Caller
) -> None:
    session = board.agenda.session
    closed_id = await board.agenda.staff.department()
    closed = await session.get_one(Department, closed_id)
    closed.status = RecordStatus.INACTIVE
    await session.commit()
    for department_id, code in (
        (closed_id, "inactive_reference"),
        (uuid.uuid7(), "invalid_reference"),
    ):
        values = {"department_id": str(department_id)}
        refused = await board.post(ANNOUNCEMENTS, publisher, ENGLISH | values)
        assert field_errors(refused) == {("department_id", code)}


async def test_the_managed_list_has_every_status_and_is_filtered(
    board: Board, publisher: Caller
) -> None:
    draft = await board.drafted(publisher, title_en="Synthetic picnic")
    told = await board.published(publisher, department_id=board.department_id)
    over = await board.done(publisher, await board.published(publisher, **ARABIC), "withdraw")
    newest_first = [over["id"], told["id"], draft["id"]]

    async def found(**params: Any) -> list[str]:
        return [each["id"] for each in (await board.get(MANAGED, publisher, **params))["items"]]

    assert await found() == newest_first
    assert await found(sort="created_at") == newest_first[::-1]
    for status, expected in (("draft", draft), ("published", told), ("withdrawn", over)):
        assert await found(status=status) == [expected["id"]]
    assert await found(department_id=str(board.department_id)) == [told["id"]]
    assert await found(q="picnic") == [draft["id"]]
    assert await found(q="تجريبي") == [over["id"]]
