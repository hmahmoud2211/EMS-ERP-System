"""Hands pending outbox events to their handlers (ARCHITECTURE §6.4, D-087). The worker runs it.

Each event is dispatched in its own transaction: the dispatcher locks the event, runs every handler
registered for its type inside a savepoint, and marks the event dispatched, all in one commit. When
a handler fails, the savepoint is rolled back, so none of the handlers' changes are kept, and the
event waits out an exponential backoff before the next attempt. After the last attempt it is left
`failed` for an operator. Delivery is at least once and in no guaranteed order.

An event type that no installed module declares fails at once. A declared type with no handlers is
simply marked dispatched. Live messages that the handlers left (`live.publish_after_commit`) go out
after the commit, and are dropped with the savepoint when a handler fails (D-091).
"""

import logging
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.shared.models.outbox import OutboxEvent, OutboxStatus
from app.shared.repositories import outbox as repository
from app.shared.services import live
from app.shared.services.outbox import Event, EventRegistry

logger = logging.getLogger("ems.outbox")

FIRST_RETRY_DELAY: Final = timedelta(seconds=30)
MAX_RETRY_DELAY: Final = timedelta(hours=1)


class Outcome(StrEnum):
    DISPATCHED = "dispatched"
    RETRIED = "retried"
    FAILED = "failed"


def retry_delay(attempts: int) -> timedelta:
    """30 seconds after the first failure, doubling each time, at most an hour."""
    return min(FIRST_RETRY_DELAY * (1 << (attempts - 1)), MAX_RETRY_DELAY)


@dataclass(frozen=True, slots=True)
class OutboxDispatcher:
    session_factory: async_sessionmaker[AsyncSession]
    events: EventRegistry
    max_attempts: int
    publisher: live.LivePublisher | None = None

    async def dispatch_due(self, limit: int) -> Counter[Outcome]:
        """Dispatches up to `limit` due events, one transaction each, and counts the outcomes."""
        outcomes: Counter[Outcome] = Counter()
        for _ in range(limit):
            async with self.session_factory() as session:
                event = await repository.lock_next_due(session)
                if event is None:
                    break
                outcome = await self._dispatch(session, event)
                await session.commit()
                messages = live.take(session)
            if messages and self.publisher is not None:
                await self.publisher.publish(messages)
            outcomes[outcome] += 1
        return outcomes

    async def delete_dispatched(self, retention: timedelta) -> int:
        async with self.session_factory() as session:
            deleted = await repository.delete_dispatched_before(session, _now() - retention)
            await session.commit()
        return deleted

    async def _dispatch(self, session: AsyncSession, event: OutboxEvent) -> Outcome:
        event.attempts += 1
        event_type = self.events.types.get(event.event_type)
        if event_type is None:
            return self._give_up(event, "UnknownEventType")
        try:
            payload = event_type.payload.model_validate(event.payload)
            delivered = Event(
                id=event.id,
                type=event.event_type,
                occurred_at=event.occurred_at,
                organization_id=event.organization_id,
                aggregate_id=event.aggregate_id,
                payload=payload,
                attempt=event.attempts,
            )
            async with session.begin_nested():
                for handler in self.events.handlers.get(event.event_type, ()):
                    await handler(session, delivered)
        except Exception as error:  # Any handler failure is retried, then reported.
            live.take(session)  # Rolled back with the savepoint.
            return self._retry(event, type(error).__name__)
        event.status = OutboxStatus.DISPATCHED
        event.dispatched_at = _now()
        event.last_error = None
        return Outcome.DISPATCHED

    def _retry(self, event: OutboxEvent, error: str) -> Outcome:
        if event.attempts >= self.max_attempts:
            return self._give_up(event, error)
        event.last_error = error
        event.available_at = _now() + retry_delay(event.attempts)
        logger.warning("outbox event retried", extra=_log_fields(event))
        return Outcome.RETRIED

    @staticmethod
    def _give_up(event: OutboxEvent, error: str) -> Outcome:
        event.status = OutboxStatus.FAILED
        event.last_error = error
        logger.error("outbox event failed", extra=_log_fields(event))
        return Outcome.FAILED


def _now() -> datetime:
    return datetime.now(UTC)


def _log_fields(event: OutboxEvent) -> dict[str, object]:
    """Ids and the error's type only: payloads never reach the logs (SECURITY §12)."""
    return {
        "event_id": str(event.id),
        "event_type": event.event_type,
        "attempts": event.attempts,
        "error": event.last_error,
        "origin_request_id": event.request_id,
    }
