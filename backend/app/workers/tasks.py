"""The worker's tasks (D-087). Each one is safe to run twice or side by side.

Task names are stable identifiers, kept in the beat schedule and in queued messages: never rename
one without draining the queue first.
"""

import logging
from collections import Counter
from datetime import timedelta

from app.core.redis import create_redis
from app.shared.services import idempotency
from app.shared.services.jobs import JobContext
from app.shared.services.live import LivePublisher, RedisLivePublisher
from app.shared.services.outbox_dispatcher import OutboxDispatcher, Outcome
from app.workers import runtime
from app.workers.celery_app import celery_app
from app.workers.runtime import SessionFactory

logger = logging.getLogger("ems.worker")


def _dispatcher(
    session_factory: SessionFactory, publisher: LivePublisher | None = None
) -> OutboxDispatcher:
    settings = runtime.worker_settings()
    return OutboxDispatcher(
        session_factory,
        runtime.worker_registry().events,
        max_attempts=settings.outbox_max_attempts,
        publisher=publisher,
    )


@celery_app.task(name="outbox.dispatch")
def dispatch_outbox() -> None:
    """Dispatches the due events, one batch per run, and starts another run while a batch fills."""
    settings = runtime.worker_settings()
    batch_size = settings.outbox_batch_size

    async def work(session_factory: SessionFactory) -> Counter[Outcome]:
        redis = create_redis(settings)  # Live updates the handlers leave (D-091).
        try:
            publisher = RedisLivePublisher(redis, settings.rate_limit_namespace)
            return await _dispatcher(session_factory, publisher).dispatch_due(batch_size)
        finally:
            await redis.aclose()

    outcomes = runtime.run_with_database(work)
    if outcomes:
        logger.info("outbox dispatched", extra={str(key): count for key, count in outcomes.items()})
    if outcomes.total() >= batch_size:
        dispatch_outbox.delay()


@celery_app.task(name="outbox.delete_dispatched")
def delete_dispatched_events() -> None:
    retention = timedelta(days=runtime.worker_settings().outbox_retention_days)

    async def work(session_factory: SessionFactory) -> int:
        return await _dispatcher(session_factory).delete_dispatched(retention)

    deleted = runtime.run_with_database(work)
    logger.info("outbox cleaned", extra={"deleted": deleted})


@celery_app.task(name="idempotency.delete_expired")
def delete_expired_idempotency_keys() -> None:
    async def work(session_factory: SessionFactory) -> int:
        async with session_factory() as session:
            deleted = await idempotency.delete_expired(session)
            await session.commit()
        return deleted

    deleted = runtime.run_with_database(work)
    logger.info("idempotency keys cleaned", extra={"deleted": deleted})


@celery_app.task(name="jobs.run")
def run_scheduled_job(name: str) -> None:
    """Runs a job a module registered (`registry.scheduled_jobs`). An unknown name is logged: the
    module that scheduled it is no longer installed."""
    registry = runtime.worker_registry()
    job = registry.scheduled_jobs.get(name)
    if job is None:
        logger.warning("unknown scheduled job", extra={"job": name})
        return

    async def work(session_factory: SessionFactory) -> int:
        return await job.run(JobContext(session_factory, registry, runtime.worker_settings()))

    handled = runtime.run_with_database(work)
    logger.info("scheduled job ran", extra={"job": name, "handled": handled})
