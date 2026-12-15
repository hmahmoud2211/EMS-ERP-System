"""Retention: a read notification is deleted a year later, with its deliveries (D-091)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.notifications.enums import Channel
from app.modules.notifications.models import Notification, NotificationDelivery
from app.modules.notifications.services.cleanup import CLEANUP_JOB, delete_read
from app.modules.notifications.tests.support import Made, Members, notification
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from tests.support.jobs import job_sessions


async def test_deletes_only_what_was_read_over_a_year_ago(
    settings: Settings, db_session: AsyncSession, registry: ModuleRegistry, members: Members
) -> None:
    now, user = datetime.now(UTC), await members.user()
    long_ago = now - timedelta(days=366)

    async def made(read_at: datetime | None) -> Made:
        return await notification(
            db_session,
            members.organization_id,
            user.id,
            channels=(Channel.EMAIL,),
            created_at=now - timedelta(days=800),
            read_at=read_at,
        )

    old, recent = await made(long_ago), await made(now - timedelta(days=364))
    unread = await made(None)
    context = JobContext(job_sessions(db_session), registry, settings)
    assert await delete_read(context, now) == 1
    assert set(await db_session.scalars(select(Notification.id))) == {recent.id, unread.id}
    left = set(await db_session.scalars(select(NotificationDelivery.notification_id)))
    assert left == {recent.id, unread.id}
    assert old.id not in left
    # As scheduled: nothing more to delete.
    assert await CLEANUP_JOB.run(context) == 0
