"""Outbox events as a handler receives them, for tests that call a handler directly."""

import uuid
from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.outbox import OutboxEvent
from app.shared.services.outbox import Event, EventType


def event_of[PayloadT: BaseModel](
    event_type: EventType[PayloadT], payload: PayloadT, *, organization_id: uuid.UUID | None
) -> Event[PayloadT]:
    return Event(
        id=uuid.uuid7(),
        type=event_type.name,
        occurred_at=datetime.now(UTC),
        organization_id=organization_id,
        aggregate_id=uuid.uuid7(),
        payload=payload,
        attempt=1,
    )


async def latest_event[PayloadT: BaseModel](
    session: AsyncSession, event_type: EventType[PayloadT]
) -> Event[PayloadT]:
    """The last event of the type that the test emitted, as the dispatcher would deliver it."""
    statement = (
        select(OutboxEvent)
        .where(OutboxEvent.event_type == event_type.name)
        .order_by(OutboxEvent.id.desc())
        .limit(1)
    )
    row = (await session.execute(statement)).scalar_one()
    return Event(
        id=row.id,
        type=row.event_type,
        occurred_at=row.occurred_at,
        organization_id=row.organization_id,
        aggregate_id=row.aggregate_id,
        payload=event_type.payload.model_validate(row.payload),
        attempt=1,
    )
