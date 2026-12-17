"""Reminders (requirements §11, D-122): `remind_minutes_before` a planned activity, whoever does it
hears of it, once per time. One that moves is reminded of again."""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import func, or_, select, update

from app.modules.crm.enums import ActivityStatus
from app.modules.crm.events import ACTIVITY_DUE, ActivityDue
from app.modules.crm.models import CrmActivity
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 200


async def remind_of_activities(context: JobContext, now: datetime | None = None) -> int:
    """Returns how many activities were reminded of, a batch per transaction."""
    now = now or datetime.now(UTC)
    minutes = CrmActivity.remind_minutes_before
    due = (
        select(CrmActivity.id)
        .where(
            CrmActivity.status == ActivityStatus.PLANNED,
            minutes.is_not(None),
            CrmActivity.scheduled_at > now,
            CrmActivity.scheduled_at - func.make_interval(0, 0, 0, 0, 0, minutes) <= now,
            or_(
                CrmActivity.reminded_for.is_(None),
                CrmActivity.reminded_for != CrmActivity.scheduled_at,
            ),
        )
        .order_by(CrmActivity.scheduled_at)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    # Not a change of the activity: whoever is editing it keeps the version they read.
    remind = (
        update(CrmActivity)
        .where(CrmActivity.id.in_(due.scalar_subquery()))
        .values(reminded_for=CrmActivity.scheduled_at, updated_at=CrmActivity.updated_at)
        .returning(CrmActivity.id, CrmActivity.organization_id, CrmActivity.scheduled_at)
        .execution_options(synchronize_session=False)
    )
    reminded = 0
    while True:
        async with context.sessions() as session:
            rows = (await session.execute(remind)).all()
            for activity_id, organization_id, scheduled_at in rows:
                await emit(
                    session,
                    ACTIVITY_DUE,
                    ActivityDue(activity_id=activity_id, scheduled_at=scheduled_at),
                    aggregate_id=activity_id,
                    organization_id=organization_id,
                )
            await session.commit()
        reminded += len(rows)
        if len(rows) < BATCH_SIZE:
            return reminded


REMINDER_JOB: Final = ScheduledJob(
    "crm.remind_of_activities", timedelta(minutes=1), remind_of_activities
)
