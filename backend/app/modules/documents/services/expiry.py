"""Renewal reminders (requirements §19, D-092): a document's owner hears of its expiry date
`remind_days_before` it, once per date. A new date is a new reminder."""

from datetime import UTC, date, datetime, timedelta
from typing import Final

from sqlalchemy import or_, select

from app.modules.documents.enums import DocumentStatus
from app.modules.documents.events import EXPIRING, DocumentExpiring
from app.modules.documents.models import Document
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 200


async def remind_of_expiry(context: JobContext, today: date | None = None) -> int:
    """Returns how many owners were to be told, a batch per transaction."""
    today = today or datetime.now(UTC).date()
    reminded = 0
    while True:
        async with context.sessions() as session:
            statement = (
                select(Document)
                .where(
                    Document.expires_on - Document.remind_days_before <= today,
                    Document.status != DocumentStatus.ARCHIVED,
                    or_(
                        Document.reminded_for.is_(None),
                        Document.reminded_for != Document.expires_on,
                    ),
                )
                .order_by(Document.id)
                .limit(BATCH_SIZE)
                .with_for_update(skip_locked=True)
            )
            documents = (await session.execute(statement)).scalars().all()
            for document in documents:
                if document.expires_on is None:  # Never: the query compares the date.
                    continue
                document.reminded_for = document.expires_on
                await emit(
                    session,
                    EXPIRING,
                    DocumentExpiring(document_id=document.id, expires_on=document.expires_on),
                    aggregate_id=document.id,
                    organization_id=document.organization_id,
                )
            await session.commit()
        reminded += len(documents)
        if len(documents) < BATCH_SIZE:
            return reminded


EXPIRY_JOB: Final = ScheduledJob(
    "documents.remind_of_expiry", timedelta(hours=24), remind_of_expiry
)
