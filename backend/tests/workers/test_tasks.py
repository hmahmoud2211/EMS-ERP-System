"""The worker's tasks, run as Celery runs them, against the test database (D-087).

A task opens its own event loop and engine and commits for real, so these tests are synchronous
and delete what they create.
"""

import uuid
from collections.abc import Awaitable, Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import BaseModel
from sqlalchemy import delete, select, update

from app.core.config import Settings
from app.shared.models.idempotency import IdempotencyKey
from app.shared.models.outbox import OutboxEvent, OutboxStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import ScheduledJob
from app.shared.services.outbox import EventType, emit
from app.workers import runtime, tasks
from app.workers.celery_app import DEFAULT_QUEUE, beat_schedule, celery_app


class WidgetCreated(BaseModel):
    code: str


CREATED = EventType("tests.widget.created", WidgetCreated)


@pytest.fixture
def worker(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> Iterator[list[uuid.UUID]]:
    """Points the worker at the test database with a test event type; yields the ids to delete."""
    registry = ModuleRegistry()
    registry.events.add_types("tests", CREATED)
    monkeypatch.setattr(runtime, "worker_settings", lambda: settings)
    monkeypatch.setattr(runtime, "worker_registry", lambda: registry)
    created: list[uuid.UUID] = []
    yield created

    async def cleanup(session_factory: runtime.SessionFactory) -> None:
        async with session_factory() as session:
            await session.execute(delete(OutboxEvent).where(OutboxEvent.id.in_(created)))
            await session.commit()

    runtime.run_with_database(cleanup)


def _committed_events(created: list[uuid.UUID], *codes: str) -> None:
    async def add(session_factory: runtime.SessionFactory) -> None:
        async with session_factory() as session:
            for code in codes:
                created.append(
                    await emit(
                        session,
                        CREATED,
                        WidgetCreated(code=code),
                        aggregate_id=uuid.uuid7(),
                        organization_id=None,
                    )
                )
            await session.commit()

    runtime.run_with_database(add)


def _query[ResultT](
    query: Callable[[runtime.SessionFactory], Awaitable[ResultT]],
) -> ResultT:
    return runtime.run_with_database(query)


async def _statuses(session_factory: runtime.SessionFactory) -> dict[uuid.UUID, str]:
    async with session_factory() as session:
        rows = await session.execute(select(OutboxEvent.id, OutboxEvent.status))
        return {row.id: row.status for row in rows}


def test_the_dispatch_task_delivers_committed_events(
    worker: list[uuid.UUID], monkeypatch: pytest.MonkeyPatch
) -> None:
    _committed_events(worker, "T-1", "T-2")
    follow_ups: list[None] = []
    monkeypatch.setattr(tasks.dispatch_outbox, "delay", lambda: follow_ups.append(None))

    tasks.dispatch_outbox()

    statuses = _query(_statuses)
    assert {statuses[event_id] for event_id in worker} == {OutboxStatus.DISPATCHED}
    assert follow_ups == []


def test_a_full_batch_starts_another_run(
    worker: list[uuid.UUID], settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    _committed_events(worker, "T-3", "T-4")
    small_batches = settings.model_copy(update={"outbox_batch_size": 1})
    monkeypatch.setattr(runtime, "worker_settings", lambda: small_batches)
    follow_ups: list[None] = []
    monkeypatch.setattr(tasks.dispatch_outbox, "delay", lambda: follow_ups.append(None))

    tasks.dispatch_outbox()

    statuses = _query(_statuses)
    assert sorted(statuses[event_id] for event_id in worker) == ["dispatched", "pending"]
    assert follow_ups == [None]


def test_the_cleanup_task_deletes_old_dispatched_events(worker: list[uuid.UUID]) -> None:
    _committed_events(worker, "T-5", "T-6")
    old, recent = worker
    long_ago = datetime.now(UTC) - timedelta(days=30)

    async def dispatch(session_factory: runtime.SessionFactory) -> None:
        async with session_factory() as session:
            await session.execute(
                update(OutboxEvent)
                .where(OutboxEvent.id.in_(worker))
                .values(status=OutboxStatus.DISPATCHED, dispatched_at=datetime.now(UTC))
            )
            await session.execute(
                update(OutboxEvent).where(OutboxEvent.id == old).values(dispatched_at=long_ago)
            )
            await session.commit()

    runtime.run_with_database(dispatch)

    tasks.delete_dispatched_events()

    statuses = _query(_statuses)
    assert old not in statuses
    assert statuses[recent] == OutboxStatus.DISPATCHED


def test_the_cleanup_task_deletes_expired_idempotency_keys(worker: list[uuid.UUID]) -> None:
    user_id, long_ago = uuid.uuid7(), datetime.now(UTC) - timedelta(days=2)

    def key(created_at: datetime) -> IdempotencyKey:
        return IdempotencyKey(
            user_id=user_id,
            endpoint="POST /api/v1/widgets",
            key=uuid.uuid4(),
            request_hash=bytes(32),
            response_status=204,
            response_body=None,
            created_at=created_at,
            expires_at=created_at + timedelta(hours=24),
        )

    async def add(session_factory: runtime.SessionFactory) -> uuid.UUID:
        async with session_factory() as session:
            live = key(datetime.now(UTC))
            session.add_all([key(long_ago), live])
            await session.commit()
            return live.id

    async def remaining(session_factory: runtime.SessionFactory) -> list[uuid.UUID]:
        async with session_factory() as session:
            statement = select(IdempotencyKey.id).where(IdempotencyKey.user_id == user_id)
            ids = list(await session.scalars(statement))
            await session.execute(delete(IdempotencyKey).where(IdempotencyKey.user_id == user_id))
            await session.commit()
            return ids

    live_id = runtime.run_with_database(add)
    tasks.delete_expired_idempotency_keys()
    assert runtime.run_with_database(remaining) == [live_id]


def test_the_celery_app_keeps_no_results_and_speaks_json() -> None:
    conf = celery_app.conf
    assert conf.task_default_queue == DEFAULT_QUEUE == "default"
    assert conf.task_ignore_result is True
    assert (conf.task_serializer, list(conf.accept_content)) == ("json", ["json"])
    assert conf.enable_utc is True


def test_the_beat_schedule_names_registered_tasks(settings: Settings) -> None:
    schedule = beat_schedule(settings)
    assert {entry["task"] for entry in schedule.values()} <= set(celery_app.tasks)
    dispatch = schedule["outbox-dispatch"]
    assert dispatch["schedule"] == settings.outbox_poll_seconds
    assert dispatch["options"] == {"expires": settings.outbox_poll_seconds}


def test_beat_runs_each_registered_job_through_one_task(settings: Settings) -> None:
    async def nothing(_: runtime.SessionFactory, __: ModuleRegistry) -> int:
        return 0

    job = ScheduledJob("tests.tidy_up", timedelta(minutes=5), nothing)
    entry = beat_schedule(settings, [job])["tests.tidy_up"]
    assert entry == {
        "task": "jobs.run",
        "schedule": timedelta(minutes=5),
        "args": ("tests.tidy_up",),
        "options": {"expires": 300.0},
    }
    # The installed modules' jobs are on the worker's own schedule.
    assert celery_app.conf.beat_schedule["approvals.escalate_overdue"]["task"] == "jobs.run"


def test_the_job_task_runs_the_registered_job(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ran: list[ModuleRegistry] = []

    async def count(session_factory: runtime.SessionFactory, registry: ModuleRegistry) -> int:
        async with session_factory() as session:
            await session.execute(select(1))
        ran.append(registry)
        return 3

    registry = ModuleRegistry()
    registry.add_scheduled_job("tests", ScheduledJob("tests.count", timedelta(minutes=1), count))
    monkeypatch.setattr(runtime, "worker_settings", lambda: settings)
    monkeypatch.setattr(runtime, "worker_registry", lambda: registry)
    tasks.run_scheduled_job.apply(args=("tests.count",)).get()
    assert ran == [registry]
    tasks.run_scheduled_job.apply(args=("tests.uninstalled",)).get()
    assert "unknown scheduled job" in caplog.text
