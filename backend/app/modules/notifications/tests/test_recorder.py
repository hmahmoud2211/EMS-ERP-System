"""Recording what an event's types describe (D-091): for whom, once, and on which channels."""

import uuid
from collections import Counter

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.enums import Channel, DeliveryStatus
from app.modules.notifications.models import Notification
from app.modules.notifications.services.recorder import CREATED
from app.modules.notifications.tests.support import (
    BEFORE_BROKEN,
    BROKEN_EVENT,
    MANDATORY,
    MANDATORY_EVENT,
    PLAIN,
    PLAIN_EVENT,
    QUIET,
    QUIET_EVENT,
    REFERENCE,
    SILENT_EVENT,
    Members,
    Switches,
    choose,
    configure,
    deliveries,
    note,
    recorded,
)
from app.modules.users.interface import UserStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.notification_types import Priority
from app.shared.services.outbox_dispatcher import Outcome
from tests.support.events import latest_event
from tests.support.jobs import Published, dispatch

EMAIL, PUSH = Channel.EMAIL, Channel.PUSH


async def _channels(session: AsyncSession, event_id: uuid.UUID) -> set[str]:
    """The channels of the event's one notification."""
    (row,) = (await recorded(session, event_id)).values()
    return set(await deliveries(session, row.id))


async def test_each_recipient_gets_one_notification(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members
) -> None:
    first, second = await members.user(), await members.user()
    record_id, published = uuid.uuid7(), Published()
    event_id = await note(
        db_session, members.organization_id, first.id, second.id, record_id=record_id
    )
    assert await dispatch(db_session, registry, published) == Counter({Outcome.DISPATCHED: 1})
    rows = await recorded(db_session, event_id)
    assert set(rows) == {first.id, second.id}
    row = rows[first.id]
    assert row.organization_id == members.organization_id
    assert (row.type_code, row.priority, row.read_at) == (PLAIN.code, Priority.NORMAL, None)
    assert (row.entity_type, row.entity_id) == ("tests.widget", record_id)
    assert row.link == f"/widgets/{record_id}"
    assert row.params == {"reference": REFERENCE}
    ((channel, delivery),) = (await deliveries(db_session, row.id)).items()
    assert (channel, delivery.status, delivery.attempts) == (EMAIL, DeliveryStatus.PENDING, 0)

    live = {message.user_id: message for message in published.messages}
    assert set(live) == {first.id, second.id}
    message = live[first.id]
    assert (message.type, message.organization_id) == (CREATED, members.organization_id)
    # Only ids: the app refetches the rest after sign-in.
    assert message.data == {"notification_id": str(row.id), "type_code": PLAIN.code}


async def test_delivering_an_event_again_adds_nothing(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members
) -> None:
    user, late = await members.user(), await members.user()
    event_id = await note(db_session, members.organization_id, user.id)
    await dispatch(db_session, registry)
    (first,) = (await recorded(db_session, event_id)).values()
    event = await latest_event(db_session, PLAIN_EVENT)
    event.payload.recipients.append(late.id)
    (handler,) = registry.events.handlers[PLAIN_EVENT.name]
    await handler(db_session, event)
    await handler(db_session, event)
    rows = await recorded(db_session, event_id)
    assert set(rows) == {user.id, late.id}
    assert rows[user.id].id == first.id
    for row in rows.values():
        assert list(await deliveries(db_session, row.id)) == [EMAIL]


async def test_only_active_members_of_the_organization_are_told(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members, others: Members
) -> None:
    member = await members.user()
    suspended = await members.user(status=UserStatus.SUSPENDED)
    elsewhere = await others.user()
    stranger = await members.factories.users.create(db_session)
    event_id = await note(
        db_session,
        members.organization_id,
        *(user.id for user in (member, suspended, elsewhere, stranger)),
        uuid.uuid7(),
    )
    await dispatch(db_session, registry)
    assert set(await recorded(db_session, event_id)) == {member.id}


async def test_nothing_is_recorded_while_the_module_is_off(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    members: Members,
    others: Members,
    switches: Switches,
) -> None:
    here, there = await members.user(), await others.user()
    switches.off.add(members.organization_id)
    off = await note(db_session, members.organization_id, here.id)
    on = await note(db_session, others.organization_id, there.id)
    assert await dispatch(db_session, registry) == Counter({Outcome.DISPATCHED: 2})
    assert await recorded(db_session, off) == {}
    assert set(await recorded(db_session, on)) == {there.id}


async def test_nothing_is_recorded_for_a_type_turned_off_there(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members, others: Members
) -> None:
    here, there = await members.user(), await others.user()
    await configure(db_session, members.organization_id, PLAIN, enabled=False)
    off = await note(db_session, members.organization_id, here.id)
    on = await note(db_session, others.organization_id, there.id)
    await dispatch(db_session, registry)
    assert await recorded(db_session, off) == {}
    assert set(await recorded(db_session, on)) == {there.id}


async def test_an_event_without_an_organization_or_a_message_tells_nobody(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members
) -> None:
    user = await members.user()
    await note(db_session, None, user.id)
    await note(db_session, members.organization_id, user.id, event_type=SILENT_EVENT)
    await note(db_session, members.organization_id)
    assert await dispatch(db_session, registry) == Counter({Outcome.DISPATCHED: 3})
    assert await db_session.scalar(select(func.count()).select_from(Notification)) == 0


async def test_a_failing_type_records_nothing_and_the_event_waits(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members
) -> None:
    """The first type's notification is rolled back with the second type's failure."""
    user, published = await members.user(), Published()
    event_id = await note(db_session, members.organization_id, user.id, event_type=BROKEN_EVENT)
    kinds = registry.notifications.for_event(BROKEN_EVENT.name)
    assert kinds[0].code == BEFORE_BROKEN.code
    assert await dispatch(db_session, registry, published) == Counter({Outcome.RETRIED: 1})
    assert await recorded(db_session, event_id) == {}
    assert published.messages == []


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ({}, {EMAIL}),
        ({"notifications.email": False}, set()),
        ({"notifications.push": True}, {EMAIL, PUSH}),
        ({"notifications.email": False, "notifications.push": True}, {PUSH}),
    ],
    ids=["defaults", "no-email", "both", "push-only"],
)
async def test_each_channel_needs_its_flag(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    members: Members,
    switches: Switches,
    flags: dict[str, bool],
    expected: set[str],
) -> None:
    switches.flags |= flags
    event_id = await note(db_session, members.organization_id, (await members.user()).id)
    await dispatch(db_session, registry)
    assert await _channels(db_session, event_id) == expected


async def test_the_organizations_settings_replace_the_types_defaults(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members, switches: Switches
) -> None:
    switches.flags["notifications.push"] = True
    user, organization_id = await members.user(), members.organization_id
    by_default = await note(db_session, organization_id, user.id, event_type=QUIET_EVENT)
    await dispatch(db_session, registry)
    assert await _channels(db_session, by_default) == set()

    await configure(db_session, organization_id, QUIET, email=True, push=False)
    await configure(db_session, organization_id, PLAIN, email=False, push=True)
    quiet = await note(db_session, organization_id, user.id, event_type=QUIET_EVENT)
    plain = await note(db_session, organization_id, user.id)
    await dispatch(db_session, registry)
    assert await _channels(db_session, quiet) == {EMAIL}
    assert await _channels(db_session, plain) == {PUSH}


async def test_each_users_choices_count_for_that_type_and_channel(
    db_session: AsyncSession, registry: ModuleRegistry, members: Members, switches: Switches
) -> None:
    switches.flags["notifications.push"] = True
    picky, plain = await members.user(), await members.user()
    await choose(db_session, picky.id, PLAIN, EMAIL, False)
    await choose(db_session, picky.id, MANDATORY, EMAIL, False)
    await choose(db_session, picky.id, QUIET, PUSH, False)
    organization_id = members.organization_id
    event_id = await note(db_session, organization_id, picky.id, plain.id)
    mandatory = await note(db_session, organization_id, picky.id, event_type=MANDATORY_EVENT)
    await dispatch(db_session, registry)
    rows = await recorded(db_session, event_id)
    assert set(await deliveries(db_session, rows[picky.id].id)) == {PUSH}
    assert set(await deliveries(db_session, rows[plain.id].id)) == {EMAIL, PUSH}
    # A mandatory type ignores the choice.
    assert await _channels(db_session, mandatory) == {EMAIL, PUSH}
    (row,) = (await recorded(db_session, mandatory)).values()
    assert (row.priority, row.link) == (Priority.HIGH, None)
