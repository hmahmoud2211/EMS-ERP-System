"""Reminders (requirements §22, D-093): `remind_minutes_before` an event starts, its organizer and
the people going hear of it, once per start. An event that moves is reminded of again."""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import func, or_, select, update

from app.modules.calendar.enums import EventStatus
from app.modules.calendar.events import COMING_UP, EventComingUp
from app.modules.calendar.models import CalendarEvent
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 200


async def remind_of_events(context: JobContext, now: datetime | None = None) -> int:
    """Returns how many events were reminded of, a batch per transaction."""
    now = now or datetime.now(UTC)
    minutes = CalendarEvent.remind_minutes_before
    due = (
        select(CalendarEvent.id)
        .where(
            CalendarEvent.status == EventStatus.SCHEDULED,
            minutes.is_not(None),
            CalendarEvent.starts_at > now,
            CalendarEvent.starts_at - func.make_interval(0, 0, 0, 0, 0, minutes) <= now,
            or_(
                CalendarEvent.reminded_for.is_(None),
                CalendarEvent.reminded_for != CalendarEvent.starts_at,
            ),
        )
        .order_by(CalendarEvent.starts_at)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    # Not a change of the event: whoever is editing it keeps the version they read.
    remind = (
        update(CalendarEvent)
        .where(CalendarEvent.id.in_(due.scalar_subquery()))
        .values(reminded_for=CalendarEvent.starts_at, updated_at=CalendarEvent.updated_at)
        .returning(CalendarEvent.id, CalendarEvent.organization_id, CalendarEvent.starts_at)
        .execution_options(synchronize_session=False)
    )
    reminded = 0
    while True:
        async with context.sessions() as session:
            rows = (await session.execute(remind)).all()
            for event_id, organization_id, starts_at in rows:
                await emit(
                    session,
                    COMING_UP,
                    EventComingUp(event_id=event_id, starts_at=starts_at),
                    aggregate_id=event_id,
                    organization_id=organization_id,
                )
            await session.commit()
        reminded += len(rows)
        if len(rows) < BATCH_SIZE:
            return reminded


REMINDER_JOB: Final = ScheduledJob(
    "calendar.remind_of_events", timedelta(minutes=1), remind_of_events
)
