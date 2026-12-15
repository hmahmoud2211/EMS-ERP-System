"""Retention (DATABASE_SCHEMA, retention periods): a notification is deleted a year after it was
read, with its deliveries. Unread ones stay."""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import delete

from app.modules.notifications.models import Notification
from app.shared.services.jobs import JobContext, ScheduledJob

RETENTION: Final = timedelta(days=365)


async def delete_read(context: JobContext, now: datetime | None = None) -> int:
    cutoff = (now or datetime.now(UTC)) - RETENTION
    async with context.sessions() as session:
        statement = delete(Notification).where(Notification.read_at < cutoff)
        deleted = len((await session.execute(statement.returning(Notification.id))).all())
        await session.commit()
    return deleted


CLEANUP_JOB: Final = ScheduledJob("notifications.delete_read", timedelta(hours=24), delete_read)
