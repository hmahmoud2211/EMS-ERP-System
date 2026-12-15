"""The outbox dispatcher: delivery, rollback of a failed delivery, backoff, giving up (D-087)."""

import uuid
from collections import Counter
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import BaseModel
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.shared.models.outbox import OutboxEvent, OutboxStatus
from app.shared.repositories import outbox as repository
from app.shared.services.live import LiveMessage, publish_after_commit
from app.shared.services.outbox import Event, EventRegistry, EventType, emit
from app.shared.services.outbox_dispatcher import OutboxDispatcher, Outcome, retry_delay
from tests.support.jobs import job_sessions
from tests.support.models import FixtureParent


class WidgetCreated(BaseModel):
    code: str


CREATED = EventType("tests.widget.created", WidgetCreated)
QUIET = EventType("tests.widget.archived", WidgetCreated)
type Handler = Callable[[AsyncSession, Event[WidgetCreated]], Awaitable[None]]


class Recorder:
    """Handlers that record what they were given and write a row, or fail."""

    def __init__(self) -> None:
        self.seen: list[tuple[str, Event[WidgetCreated]]] = []

    def writer(self, name: str) -> Handler:
        async def handle(session: AsyncSession, event: Event[WidgetCreated]) -> None:
            self.seen.append((name, event))
            session.add(FixtureParent(code=f"{event.payload.code}-{name}"))
            await session.flush()

        return handle

    def failing(self) -> Handler:
        async def fail(_: AsyncSession, event: Event[WidgetCreated]) -> None:
            self.seen.append(("failing", event))
            msg = "synthetic failure carrying W-SECRET"
            raise RuntimeError(msg)

        return fail


def _events(*handlers: Handler) -> EventRegistry:
    events = EventRegistry()
    events.add_types("tests", CREATED, QUIET)
    for handler in handlers:
        events.add_handler(CREATED, handler)
    return events


@pytest.fixture
def session_factory(db_session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    """Sessions on the test's connection, so everything the dispatcher commits is rolled back."""
    return job_sessions(db_session)


async def _emit(
    session: AsyncSession, code: str, event_type: EventType[Any] = CREATED
) -> uuid.UUID:
    event_id = await emit(
        session,
        event_type,
        WidgetCreated(code=code),
        aggregate_id=uuid.uuid7(),
        organization_id=None,
    )
    await session.commit()
    return event_id


async def _event(session: AsyncSession, event_id: uuid.UUID) -> OutboxEvent:
    event = await session.get(OutboxEvent, event_id, populate_existing=True)
    assert event is not None
    return event


async def _codes(session: AsyncSession) -> set[str]:
    return set(await session.scalars(select(FixtureParent.code)))


async def _make_due(session: AsyncSession, event_id: uuid.UUID) -> None:
    past = datetime.now(UTC) - timedelta(days=1)
    await session.execute(
        update(OutboxEvent).where(OutboxEvent.id == event_id).values(available_at=past)
    )
    await session.commit()


async def test_an_event_reaches_every_handler_and_is_marked_dispatched(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder = Recorder()
    event_id = await _emit(db_session, "W-1")
    dispatcher = OutboxDispatcher(
        session_factory, _events(recorder.writer("a"), recorder.writer("b")), max_attempts=3
    )

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.DISPATCHED: 1})

    assert [name for name, _ in recorder.seen] == ["a", "b"]
    delivered = recorder.seen[0][1]
    assert (delivered.id, delivered.type, delivered.attempt) == (event_id, CREATED.name, 1)
    assert delivered.payload == WidgetCreated(code="W-1")
    assert await _codes(db_session) == {"W-1-a", "W-1-b"}
    event = await _event(db_session, event_id)
    assert (event.status, event.attempts, event.last_error) == (OutboxStatus.DISPATCHED, 1, None)
    assert event.dispatched_at is not None
    # Nothing is due any more.
    assert await dispatcher.dispatch_due(limit=10) == Counter()


async def test_a_failed_delivery_keeps_no_handler_changes_and_waits_to_retry(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder = Recorder()
    event_id = await _emit(db_session, "W-2")
    dispatcher = OutboxDispatcher(
        session_factory, _events(recorder.writer("a"), recorder.failing()), max_attempts=3
    )
    before = datetime.now(UTC)

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.RETRIED: 1})

    assert await _codes(db_session) == set()
    event = await _event(db_session, event_id)
    assert (event.status, event.attempts) == (OutboxStatus.PENDING, 1)
    # The exception's type only: its message could carry data.
    assert event.last_error == "RuntimeError"
    assert event.available_at >= before + retry_delay(1)
    assert await dispatcher.dispatch_due(limit=10) == Counter()


async def test_an_event_is_left_failed_after_the_last_attempt(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder = Recorder()
    event_id = await _emit(db_session, "W-3")
    dispatcher = OutboxDispatcher(session_factory, _events(recorder.failing()), max_attempts=2)

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.RETRIED: 1})
    await _make_due(db_session, event_id)
    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.FAILED: 1})

    event = await _event(db_session, event_id)
    assert (event.status, event.attempts, event.last_error) == (
        OutboxStatus.FAILED,
        2,
        "RuntimeError",
    )
    assert [delivered.attempt for _, delivered in recorder.seen] == [1, 2]
    await _make_due(db_session, event_id)
    assert await dispatcher.dispatch_due(limit=10) == Counter()


async def test_an_event_type_no_module_declares_fails_at_once(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    event_id = await _emit(db_session, "W-4")
    dispatcher = OutboxDispatcher(session_factory, EventRegistry(), max_attempts=5)

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.FAILED: 1})
    event = await _event(db_session, event_id)
    assert (event.status, event.last_error) == (OutboxStatus.FAILED, "UnknownEventType")


async def test_a_declared_event_type_without_handlers_is_dispatched(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    event_id = await _emit(db_session, "W-5", QUIET)
    dispatcher = OutboxDispatcher(session_factory, _events(), max_attempts=5)

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.DISPATCHED: 1})
    assert (await _event(db_session, event_id)).status == OutboxStatus.DISPATCHED


async def test_a_payload_that_no_longer_validates_is_retried(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder = Recorder()
    event_id = await _emit(db_session, "W-6")
    await db_session.execute(
        update(OutboxEvent).where(OutboxEvent.id == event_id).values(payload={"name": "W-6"})
    )
    await db_session.commit()
    dispatcher = OutboxDispatcher(session_factory, _events(recorder.writer("a")), max_attempts=5)

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.RETRIED: 1})
    assert recorder.seen == []
    assert (await _event(db_session, event_id)).last_error == "ValidationError"


async def test_a_run_dispatches_at_most_its_limit(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    for code in ("W-7", "W-8", "W-9"):
        await _emit(db_session, code)
    dispatcher = OutboxDispatcher(session_factory, _events(), max_attempts=5)

    assert await dispatcher.dispatch_due(limit=2) == Counter({Outcome.DISPATCHED: 2})
    assert await dispatcher.dispatch_due(limit=2) == Counter({Outcome.DISPATCHED: 1})


async def test_old_dispatched_events_are_deleted(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    old, recent, pending = [await _emit(db_session, code) for code in ("W-10", "W-11", "W-12")]
    dispatcher = OutboxDispatcher(session_factory, _events(), max_attempts=5)
    await db_session.execute(
        update(OutboxEvent)
        .where(OutboxEvent.id == pending)
        .values(available_at=datetime.max.replace(tzinfo=UTC))
    )
    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.DISPATCHED: 2})
    eight_days_ago = datetime.now(UTC) - timedelta(days=8)
    await db_session.execute(
        update(OutboxEvent).where(OutboxEvent.id == old).values(dispatched_at=eight_days_ago)
    )
    await db_session.commit()

    assert await dispatcher.delete_dispatched(timedelta(days=7)) == 1
    remaining = set(await db_session.scalars(select(OutboxEvent.id)))
    assert remaining == {recent, pending}


class Publisher:
    """Records what is published, and which codes are visible on another session by then."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self.factory = factory
        self.published: list[tuple[list[LiveMessage], set[str]]] = []

    async def publish(self, messages: list[LiveMessage]) -> None:
        async with self.factory() as session:
            self.published.append((messages, await _codes(session)))


def _announcing(message: LiveMessage) -> Handler:
    async def handle(session: AsyncSession, _: Event[WidgetCreated]) -> None:
        publish_after_commit(session, message)

    return handle


async def test_live_messages_go_out_after_the_commit(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder, publisher = Recorder(), Publisher(session_factory)
    message = LiveMessage(uuid.uuid7(), None, "tests.changed")
    await _emit(db_session, "W-20")
    await _emit(db_session, "W-21", QUIET)
    dispatcher = OutboxDispatcher(
        session_factory,
        _events(_announcing(message), recorder.writer("a")),
        max_attempts=3,
        publisher=publisher,
    )

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.DISPATCHED: 2})
    # The later handler's row is there too, and an event that left no message publishes nothing.
    assert publisher.published == [([message], {"W-20-a"})]


async def test_a_failed_delivery_publishes_nothing(
    db_session: AsyncSession, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    recorder, publisher = Recorder(), Publisher(session_factory)
    message = LiveMessage(uuid.uuid7(), None, "tests.changed")
    await _emit(db_session, "W-22")
    dispatcher = OutboxDispatcher(
        session_factory,
        _events(_announcing(message), recorder.failing()),
        max_attempts=3,
        publisher=publisher,
    )

    assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.RETRIED: 1})
    assert publisher.published == []


def test_the_retry_delay_doubles_up_to_an_hour() -> None:
    delays = [retry_delay(attempts) for attempts in range(1, 10)]
    assert delays[:4] == [timedelta(seconds=s) for s in (30, 60, 120, 240)]
    assert delays[-1] == timedelta(hours=1)
    assert delays == sorted(delays)


async def test_an_event_another_worker_holds_is_skipped(db_engine: AsyncEngine) -> None:
    """Real commits on two connections: SKIP LOCKED is what lets workers run side by side."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    async with factory() as setup:
        event_id = await _emit(setup, "W-13")
    try:
        dispatcher = OutboxDispatcher(factory, _events(), max_attempts=5)
        async with factory() as other_worker:
            held = await repository.lock_next_due(other_worker)
            assert held is not None
            assert held.id == event_id
            assert await dispatcher.dispatch_due(limit=10) == Counter()
            await other_worker.rollback()
        assert await dispatcher.dispatch_due(limit=10) == Counter({Outcome.DISPATCHED: 1})
    finally:
        async with factory() as cleanup:
            await cleanup.execute(delete(OutboxEvent).where(OutboxEvent.id == event_id))
            await cleanup.commit()
