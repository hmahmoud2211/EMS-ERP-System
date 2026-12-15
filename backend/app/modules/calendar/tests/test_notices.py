"""Whom the calendar tells, and what (D-091, D-093)."""

import string
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.modules.calendar.enums import AttendeeResponse, EventStatus
from app.modules.calendar.events import (
    CANCELLED,
    COMING_UP,
    INVITED,
    MOVED,
    UNINVITED,
    EventChanged,
    EventComingUp,
    InvitationsChanged,
)
from app.modules.calendar.permissions import EVENTS_CREATE
from app.modules.calendar.tests.support import EVENTS, Agenda, ahead
from app.modules.notifications.tests.support import told_about
from app.shared.registries import ModuleRegistry
from app.shared.services.notification_types import NotificationMessage, Priority
from app.shared.services.outbox import EventType
from tests.support.events import event_of
from tests.support.jobs import dispatch

ACCEPTED, DECLINED = AttendeeResponse.ACCEPTED, AttendeeResponse.DECLINED
KINDS: dict[str, EventType[Any]] = {
    "calendar.invited": INVITED,
    "calendar.uninvited": UNINVITED,
    "calendar.moved": MOVED,
    "calendar.cancelled": CANCELLED,
    "calendar.coming_up": COMING_UP,
}


class Desk:
    """What each notification type says of an event of the agenda."""

    def __init__(self, agenda: Agenda, registry: ModuleRegistry) -> None:
        self.agenda = agenda
        self.types = registry.notifications.types

    async def says(self, code: str, payload: BaseModel) -> NotificationMessage | None:
        event = event_of(KINDS[code], payload, organization_id=self.agenda.organization_id)
        return await self.types[code].describe(self.agenda.session, event)

    async def told(self, code: str, payload: BaseModel) -> set[uuid.UUID]:
        message = await self.says(code, payload)
        return set(message.recipient_user_ids) if message else set()


@pytest.fixture
def desk(agenda: Agenda, registry: ModuleRegistry) -> Desk:
    return Desk(agenda, registry)


async def test_the_invited_hear_of_it_with_its_title_and_date(desk: Desk) -> None:
    organizer, guest, earlier = await desk.agenda.people(3)
    # 23:30 in Cairo's winter: still the 10th there, as in UTC; at 22:30 UTC it is the 11th.
    starts_at = datetime(2030, 1, 10, 22, 30, tzinfo=UTC)
    event_id = await desk.agenda.event(
        organizer, guest, earlier, title="Synthetic review", starts_at=starts_at
    )
    payload = InvitationsChanged(event_id=event_id, user_ids=[guest.user_id])
    message = await desk.says("calendar.invited", payload)
    assert message is not None
    assert message.recipient_user_ids == {guest.user_id}
    assert message.params == {"title": "Synthetic review", "date": "2030-01-11"}
    assert (message.entity_type, message.entity_id) == ("calendar.event", event_id)
    kind = desk.types["calendar.invited"]
    assert (kind.priority, kind.link_for(message)) == (Priority.NORMAL, f"/calendar/{event_id}")


async def test_an_all_day_event_is_told_by_its_first_day(desk: Desk) -> None:
    """Also when the organization's time zone was another one, here Tokyo's, when it was planned."""
    organizer, guest = await desk.agenda.people(2)
    event_id = await desk.agenda.event(
        organizer,
        guest,
        starts_at=datetime(2030, 1, 9, 15, tzinfo=UTC),
        ends_at=datetime(2030, 1, 11, 15, tzinfo=UTC),
        starts_on=date(2030, 1, 10),
        ends_on=date(2030, 1, 11),
    )
    message = await desk.says("calendar.moved", EventChanged(event_id=event_id))
    assert message is not None
    assert message.params["date"] == "2030-01-10"


async def test_whoever_was_invited_again_is_not_told_they_were_left_out(desk: Desk) -> None:
    organizer, back, gone = await desk.agenda.people(3)
    event_id = await desk.agenda.event(organizer, back)
    ids = [back.user_id, gone.user_id]
    payload = InvitationsChanged(event_id=event_id, user_ids=ids)
    assert await desk.told("calendar.uninvited", payload) == {gone.user_id}
    # And an invitation withdrawn meanwhile is told to nobody.
    assert await desk.told("calendar.invited", payload) == {back.user_id}
    message = await desk.says("calendar.uninvited", payload)
    assert message is not None
    # The event may not be theirs to open any more.
    assert desk.types["calendar.uninvited"].link_for(message) == "/calendar"


async def test_whoever_declined_hears_no_more_of_it(desk: Desk) -> None:
    organizer, going, undecided, absent = await desk.agenda.people(4)
    answers = [ACCEPTED, AttendeeResponse.PENDING, DECLINED]
    event_id = await desk.agenda.event(organizer, going, undecided, absent, answers=answers)
    coming = {going.user_id, undecided.user_id}
    assert await desk.told("calendar.moved", EventChanged(event_id=event_id)) == coming
    reminder = EventComingUp(event_id=event_id, starts_at=ahead())
    # The organizer planned it, and is reminded of it like the others.
    assert await desk.told("calendar.coming_up", reminder) == coming | {organizer.user_id}
    (await desk.agenda.reload(event_id)).status = EventStatus.CANCELLED
    await desk.agenda.session.commit()
    assert await desk.told("calendar.cancelled", EventChanged(event_id=event_id)) == coming


@pytest.mark.parametrize("now", ["cancelled", "over", "gone"])
async def test_what_is_out_of_date_tells_nobody(desk: Desk, now: str) -> None:
    organizer, guest = await desk.agenda.people(2)
    states: dict[str, dict[str, Any]] = {
        "cancelled": {"status": EventStatus.CANCELLED},
        "over": {"starts_at": ahead(-2)},
        "gone": {},
    }
    values = states[now]
    event_id = await desk.agenda.event(organizer, guest, **values)
    if now == "gone":
        event_id = uuid.uuid7()
    people = InvitationsChanged(event_id=event_id, user_ids=[guest.user_id])
    starts_at = values.get("starts_at", ahead())
    payloads: dict[str, BaseModel] = {
        "calendar.invited": people,
        "calendar.uninvited": people,
        "calendar.moved": EventChanged(event_id=event_id),
        "calendar.coming_up": EventComingUp(event_id=event_id, starts_at=starts_at),
    }
    for code, payload in payloads.items():
        assert await desk.says(code, payload) is None, code


async def test_an_event_planned_again_is_not_told_as_cancelled(desk: Desk) -> None:
    organizer, guest = await desk.agenda.people(2)
    event_id = await desk.agenda.event(organizer, guest)
    assert await desk.says("calendar.cancelled", EventChanged(event_id=event_id)) is None


async def test_a_reminder_of_an_earlier_start_tells_nobody(desk: Desk) -> None:
    """The new time has a reminder of its own."""
    organizer, guest = await desk.agenda.people(2)
    event_id = await desk.agenda.event(organizer, guest)
    earlier = EventComingUp(event_id=event_id, starts_at=ahead() - timedelta(hours=1))
    assert await desk.told("calendar.coming_up", earlier) == set()


async def test_an_invitation_reaches_the_guests_notifications(
    client: httpx.AsyncClient, agenda: Agenda, registry: ModuleRegistry
) -> None:
    """From the API, through the outbox, to the app."""
    organizer, guest = await agenda.people(2)
    body = {
        "title": "Synthetic review",
        "event_type": "meeting",
        "visibility": "invitees",
        "starts_at": ahead().isoformat(),
        "ends_at": ahead(hour=11).isoformat(),
        "attendee_user_ids": [str(guest.user_id)],
    }
    caller = agenda.caller(organizer, EVENTS_CREATE)
    response = await client.post(EVENTS, headers=caller.headers, json=body)
    event_id = uuid.UUID(response.json()["id"])
    await dispatch(agenda.session, registry)
    [notification] = await told_about(agenda.session, event_id)
    assert notification.recipient_user_id == guest.user_id
    assert notification.link == f"/calendar/{event_id}"


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_type_has_its_texts_and_the_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    own = [k for k in registry.notifications.types.values() if k.module_id == "calendar"]
    assert {kind.code for kind in own} == set(KINDS)
    for kind in own:
        for part in ("title", "body", "preview"):
            assert has_message(kind.text_key(part), locale), kind.text_key(part)
        assert _placeholders(translate(kind.text_key("body"), locale)) == {"title", "date"}
        # Email and push carry the preview (requirements §22).
        assert _placeholders(translate(kind.text_key("preview"), locale)) == set()
    reminder = registry.notifications.types["calendar.coming_up"]
    assert (reminder.email, reminder.priority) == (False, Priority.HIGH)


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}
