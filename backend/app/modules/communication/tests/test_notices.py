"""Who hears of an announcement (D-111): those it is for, once, when it is published."""

import uuid

from app.core.i18n import translate
from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.events import PUBLISHED, AnnouncementPublished
from app.modules.communication.models import Announcement
from app.modules.communication.services.notices import NOTIFICATION_TYPES
from app.modules.communication.tests.support import ARABIC, ENGLISH, Board
from app.modules.employees.tests.api import set_status
from app.modules.notifications.tests.support import told_about
from app.shared.services.outbox import Event
from tests.support.access import Caller
from tests.support.jobs import dispatch

KIND = "communication.announcement_published"


async def told(board: Board, announcement_id: str) -> set[uuid.UUID]:
    await dispatch(board.agenda.session, board.registry)
    notices = await told_about(board.agenda.session, uuid.UUID(announcement_id))
    return {each.recipient_user_id for each in notices}


async def test_those_it_is_for_hear_of_it(board: Board, publisher: Caller, reader: Caller) -> None:
    """With an account, and while they work here. Whoever published it knows."""
    department = await board.agenda.staff.department()
    under = await board.agenda.staff.department(department)
    there, below = [await board.agenda.person(department_id=each) for each in (department, under)]
    gone = await board.agenda.person(department_id=department)
    await set_status(board.agenda.session, gone.employee_id, "left", left_on=board.now.date())
    for_some = await board.drafted(publisher, department_id=department)
    assert await told(board, for_some["id"]) == set()
    await board.done(publisher, for_some, "publish")
    assert await told(board, for_some["id"]) == {there.user_id, below.user_id}
    for_all = await board.published(publisher)
    everybody = await told(board, for_all["id"])
    assert everybody >= {there.user_id, below.user_id, reader.user_id}
    assert not everybody & {gone.user_id, publisher.user_id}


async def test_a_correction_tells_nobody_again(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    published = await board.published(publisher)
    await told(board, published["id"])
    corrected = (await board.changed(publisher, published, body_en="Corrected")).json()
    await board.done(publisher, corrected, "withdraw")
    await dispatch(board.agenda.session, board.registry)
    notices = await told_about(board.agenda.session, uuid.UUID(published["id"]))
    assert len([each for each in notices if each.recipient_user_id == reader.user_id]) == 1


async def test_the_message_has_the_title_in_the_app_only(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    """In the reader's language, or else in the other."""
    in_english, in_arabic = ENGLISH["title_en"], ARABIC["title_ar"]
    both = await board.published(publisher, **ARABIC)
    english = await board.published(publisher)
    arabic = await board.published(publisher, title_en=None, body_en=None, **ARABIC)
    for announcement, titles in (
        (both, {"en": in_english, "ar": in_arabic}),
        (english, {"en": in_english, "ar": in_english}),
        (arabic, {"en": in_arabic, "ar": in_arabic}),
    ):
        await told(board, announcement["id"])
        [notice, *_] = await told_about(board.agenda.session, uuid.UUID(announcement["id"]))
        assert notice.link == f"/communication/{announcement['id']}"
        for locale, title in titles.items():
            assert translate(f"notifications.{KIND}.body", locale, notice.params) == title
            preview = translate(f"notifications.{KIND}.preview", locale, notice.params)
            assert title not in preview
    [kind] = NOTIFICATION_TYPES
    assert (kind.email, kind.push) == (False, True)


async def test_one_that_was_withdrawn_meanwhile_is_no_news(
    board: Board, publisher: Caller, reader: Caller
) -> None:
    published = await board.drafted(publisher)
    session = board.agenda.session
    announcement_id = uuid.UUID(published["id"])
    event = Event(
        id=uuid.uuid7(),
        type=PUBLISHED.name,
        occurred_at=board.now,
        organization_id=board.organization_id,
        aggregate_id=announcement_id,
        payload=AnnouncementPublished(announcement_id=announcement_id),
        attempt=1,
    )
    [kind] = NOTIFICATION_TYPES
    now = await board.done(publisher, published, "publish")
    message = await kind.describe(session, event)
    assert message is not None
    assert reader.user_id in message.recipient_user_ids
    await board.done(publisher, now, "withdraw")
    stored = await session.get_one(Announcement, announcement_id, populate_existing=True)
    assert stored.status == AnnouncementStatus.WITHDRAWN
    assert await kind.describe(session, event) is None
