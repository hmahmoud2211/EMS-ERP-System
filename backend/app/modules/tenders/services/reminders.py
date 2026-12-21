"""Reminders (D-129): `remind_minutes_before` a deadline of a pending tender, its owner hears of
it, once per time. A deadline that moves is reminded of again. The submission deadline only
matters until the tender is handed in."""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import and_, func, or_, select, update

from app.modules.tenders.enums import PENDING, DeadlineKind, TenderStatus
from app.modules.tenders.events import DEADLINE_DUE, DeadlineDue
from app.modules.tenders.models import Tender, TenderDeadline
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 200


async def remind_of_deadlines(context: JobContext, now: datetime | None = None) -> int:
    """Returns how many deadlines were reminded of, a batch per transaction."""
    now = now or datetime.now(UTC)
    minutes = TenderDeadline.remind_minutes_before
    due = (
        select(TenderDeadline.id)
        .join(
            Tender,
            and_(
                Tender.organization_id == TenderDeadline.organization_id,
                Tender.id == TenderDeadline.tender_id,
            ),
        )
        .where(
            minutes.is_not(None),
            TenderDeadline.due_at > now,
            TenderDeadline.due_at - func.make_interval(0, 0, 0, 0, 0, minutes) <= now,
            or_(
                TenderDeadline.reminded_for.is_(None),
                TenderDeadline.reminded_for != TenderDeadline.due_at,
            ),
            Tender.status.in_(PENDING),
            or_(
                TenderDeadline.kind != DeadlineKind.SUBMISSION,
                Tender.status == TenderStatus.OPEN,
            ),
        )
        .order_by(TenderDeadline.due_at)
        .limit(BATCH_SIZE)
        .with_for_update(of=TenderDeadline, skip_locked=True)
    )
    # Not a change of the deadline: whoever is editing it keeps the version they read.
    remind = (
        update(TenderDeadline)
        .where(TenderDeadline.id.in_(due.scalar_subquery()))
        .values(reminded_for=TenderDeadline.due_at, updated_at=TenderDeadline.updated_at)
        .returning(TenderDeadline.id, TenderDeadline.organization_id, TenderDeadline.due_at)
        .execution_options(synchronize_session=False)
    )
    reminded = 0
    while True:
        async with context.sessions() as session:
            rows = (await session.execute(remind)).all()
            for deadline_id, organization_id, due_at in rows:
                await emit(
                    session,
                    DEADLINE_DUE,
                    DeadlineDue(deadline_id=deadline_id, due_at=due_at),
                    aggregate_id=deadline_id,
                    organization_id=organization_id,
                )
            await session.commit()
        reminded += len(rows)
        if len(rows) < BATCH_SIZE:
            return reminded


REMINDER_JOB: Final = ScheduledJob(
    "tenders.remind_of_deadlines", timedelta(minutes=1), remind_of_deadlines
)
