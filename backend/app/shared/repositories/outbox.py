"""Queries of the transactional outbox (DATABASE_SCHEMA §8). Repositories never commit."""

from datetime import datetime
from typing import Any, cast

from sqlalchemy import CursorResult, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.outbox import OutboxEvent, OutboxStatus


def add(session: AsyncSession, event: OutboxEvent) -> None:
    session.add(event)


async def lock_next_due(session: AsyncSession) -> OutboxEvent | None:
    """The oldest pending event that is due, locked until the transaction ends.

    Events another worker holds are skipped, so workers never wait for each other or take the same
    event twice.
    """
    statement = (
        select(OutboxEvent)
        .where(OutboxEvent.status == OutboxStatus.PENDING, OutboxEvent.available_at <= func.now())
        .order_by(OutboxEvent.available_at, OutboxEvent.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    event: OutboxEvent | None = await session.scalar(statement)
    return event


async def delete_dispatched_before(session: AsyncSession, cutoff: datetime) -> int:
    statement = delete(OutboxEvent).where(
        OutboxEvent.status == OutboxStatus.DISPATCHED, OutboxEvent.dispatched_at < cutoff
    )
    # A DELETE returns a cursor result, which counts the rows.
    result = cast(CursorResult[Any], await session.execute(statement))
    return result.rowcount
