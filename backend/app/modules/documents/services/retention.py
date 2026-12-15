"""Retention (requirements §19, D-092): how long a document is kept, and what happens then.

The period counts from the upload of the current version. Until it ends the document can't be
deleted. The daily job then carries out the policy once, and tells the owner:

- `review`: the owner decides;
- `archive`: the document is archived;
- `delete`: it is archived, and deleted for good 30 days later, unless somebody restores it, gives
  it a new version, or changes its policy first.

A document in approval waits until it is decided. The organization sets every period (Q-007).
"""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import ColumnElement, Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.enums import DOCUMENT, IN_APPROVAL, DocumentStatus, RetentionAction
from app.modules.documents.events import RETENTION_ENDED, RetentionEnded
from app.modules.documents.models import Document, DocumentVersion, RetentionPolicy
from app.modules.documents.services.files import file_owner
from app.shared.services.files.attachments import release
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

# Between archiving and deleting for good.
NOTICE: Final = timedelta(days=30)


def _ends_at() -> ColumnElement[datetime]:
    days = func.make_interval(0, 0, 0, RetentionPolicy.retain_days)
    ends: ColumnElement[datetime] = DocumentVersion.created_at + days
    return ends


def _retained[*ColumnsT](statement: Select[*ColumnsT]) -> Select[*ColumnsT]:
    """Joins each document to its policy and its current version."""
    return statement.join(RetentionPolicy, RetentionPolicy.id == Document.retention_policy_id).join(
        DocumentVersion,
        and_(
            DocumentVersion.document_id == Document.id,
            DocumentVersion.version_no == Document.current_version_no,
        ),
    )


async def retained_until(session: AsyncSession, document: Document) -> datetime | None:
    """When its retention period ends, or None without a policy."""
    statement = _retained(select(_ends_at()).select_from(Document)).where(
        Document.id == document.id
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def apply_retention(context: JobContext, now: datetime | None = None) -> int:
    """Carries out the policies that are due, one document per transaction; returns how many."""
    now = now or datetime.now(UTC)
    due = and_(Document.retention_applied_at.is_(None), _ends_at() <= now)
    last_day = and_(
        RetentionPolicy.action == RetentionAction.DELETE,
        Document.status == DocumentStatus.ARCHIVED,
        Document.retention_applied_at <= now - NOTICE,
    )
    handled = 0
    while True:
        async with context.sessions() as session:
            statement = (
                _retained(select(Document, RetentionPolicy.action))
                .where(Document.status.not_in(IN_APPROVAL), or_(due, last_day))
                .order_by(Document.id)
                .limit(1)
                .with_for_update(of=Document, skip_locked=True)
            )
            row = (await session.execute(statement)).one_or_none()
            if row is None:
                return handled
            document, action = row
            if document.retention_applied_at is not None:
                await remove(session, document)
            else:
                await _carry_out(session, document, RetentionAction(action), now)
            await session.commit()
        handled += 1


async def _carry_out(
    session: AsyncSession, document: Document, action: RetentionAction, now: datetime
) -> None:
    if action is not RetentionAction.REVIEW and document.status != DocumentStatus.ARCHIVED:
        document.status = DOCUMENT.target("archive", document.status)
    document.retention_applied_at = now
    await emit(
        session,
        RETENTION_ENDED,
        RetentionEnded(document_id=document.id, action=action),
        aggregate_id=document.id,
        organization_id=document.organization_id,
    )


async def remove(session: AsyncSession, document: Document) -> None:
    """Deletes the document and its versions; the cleanup job deletes their files."""
    owner = file_owner(document)
    await session.delete(document)
    await session.flush()
    await release(session, owner)


RETENTION_JOB: Final = ScheduledJob(
    "documents.apply_retention", timedelta(hours=24), apply_retention
)
