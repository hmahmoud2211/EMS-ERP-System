"""The daily retention job: what each policy does, when, and once (D-092, Q-007)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.enums import DocumentStatus, RetentionAction
from app.modules.documents.events import RETENTION_ENDED
from app.modules.documents.models import DocumentVersion
from app.modules.documents.services.retention import NOTICE, apply_retention
from app.modules.documents.tests.support import Library
from app.shared.models.files import FileStatus
from app.shared.models.outbox import OutboxEvent
from app.shared.services.jobs import JobContext

NOW = datetime(2026, 12, 15, 3, 0, tzinfo=UTC)
PERIOD = 30
REVIEW, ARCHIVE, DELETE = RetentionAction


async def under(
    library: Library,
    action: RetentionAction,
    uploaded: datetime = NOW - timedelta(days=PERIOD),
    **values: Any,
) -> uuid.UUID:
    """A document whose current version was uploaded then: by default, just due."""
    policy_id = await library.policy(action, days=PERIOD)
    document_id = await library.document(
        await library.person(), retention_policy_id=policy_id, **values
    )
    await uploaded_at(library, document_id, uploaded)
    return document_id


async def uploaded_at(
    library: Library, document_id: uuid.UUID, moment: datetime, version_no: int = 1
) -> None:
    statement = (
        update(DocumentVersion)
        .where(DocumentVersion.document_id == document_id, DocumentVersion.version_no == version_no)
        .values(created_at=moment)
    )
    await library.session.execute(statement)
    await library.session.commit()


async def actions_told(session: AsyncSession, document_id: uuid.UUID) -> list[str]:
    statement = select(OutboxEvent.payload).where(
        OutboxEvent.event_type == RETENTION_ENDED.name, OutboxEvent.aggregate_id == document_id
    )
    return [payload["action"] for payload in (await session.execute(statement)).scalars()]


@pytest.mark.parametrize(
    ("action", "after"), [(REVIEW, "draft"), (ARCHIVE, "archived"), (DELETE, "archived")]
)
async def test_carries_out_a_policy_once_when_its_period_ends(
    library: Library, jobs: JobContext, action: RetentionAction, after: str
) -> None:
    document_id = await under(library, action)
    assert await apply_retention(jobs, NOW - timedelta(seconds=1)) == 0
    assert await apply_retention(jobs, NOW) == 1
    document = await library.reload(document_id)
    assert (document.status, document.retention_applied_at) == (after, NOW)
    assert await actions_told(library.session, document_id) == [action]
    assert await apply_retention(jobs, NOW + timedelta(days=1)) == 0
    assert await actions_told(library.session, document_id) == [action]


async def test_deletes_for_good_only_after_the_notice(library: Library, jobs: JobContext) -> None:
    document_id = await under(library, DELETE)
    file_id = await library.version(document_id, await library.person())
    await uploaded_at(library, document_id, NOW - timedelta(days=PERIOD), version_no=2)
    await apply_retention(jobs, NOW)
    assert await apply_retention(jobs, NOW + NOTICE - timedelta(seconds=1)) == 0
    assert await library.exists(document_id)
    assert await apply_retention(jobs, NOW + NOTICE) == 1
    assert not await library.exists(document_id)
    assert (await library.file(file_id)).status == FileStatus.RELEASED


@pytest.mark.parametrize("action", [REVIEW, ARCHIVE])
async def test_other_policies_never_delete(
    library: Library, jobs: JobContext, action: RetentionAction
) -> None:
    document_id = await under(library, action)
    await apply_retention(jobs, NOW)
    assert await apply_retention(jobs, NOW + timedelta(days=3650)) == 0
    assert await library.exists(document_id)


async def test_the_period_counts_from_the_current_version(
    library: Library, jobs: JobContext
) -> None:
    document_id = await under(library, ARCHIVE, NOW - timedelta(days=400))
    await library.version(document_id, await library.person())
    await uploaded_at(library, document_id, NOW - timedelta(days=PERIOD - 1), version_no=2)
    assert await apply_retention(jobs, NOW) == 0
    assert await apply_retention(jobs, NOW + timedelta(days=1)) == 1


@pytest.mark.parametrize("status", [DocumentStatus.IN_REVIEW, DocumentStatus.RETURNED])
async def test_a_document_in_approval_waits(
    library: Library, jobs: JobContext, status: DocumentStatus
) -> None:
    document_id = await under(library, DELETE, status=status)
    assert await apply_retention(jobs, NOW) == 0
    assert (await library.reload(document_id)).status == status


async def test_a_document_archived_before_is_deleted_after_its_own_notice(
    library: Library, jobs: JobContext
) -> None:
    document_id = await under(library, DELETE, status=DocumentStatus.ARCHIVED)
    assert await apply_retention(jobs, NOW) == 1
    assert await library.exists(document_id)
    assert await actions_told(library.session, document_id) == [DELETE]


async def test_a_restored_document_is_archived_again_and_not_deleted_on_the_old_notice(
    library: Library, jobs: JobContext
) -> None:
    document_id = await under(library, DELETE)
    await apply_retention(jobs, NOW)
    document = await library.reload(document_id)
    # As `restore` leaves it, the day before the notice ends.
    document.status, document.retention_applied_at = DocumentStatus.DRAFT, None
    await library.session.commit()
    last_day = NOW + NOTICE
    assert await apply_retention(jobs, last_day) == 1
    document = await library.reload(document_id)
    assert (document.status, document.retention_applied_at) == ("archived", last_day)


async def test_never_deletes_a_document_that_is_not_archived(
    library: Library, jobs: JobContext
) -> None:
    """Whatever the job's own bookkeeping says."""
    document_id = await under(library, DELETE, retention_applied_at=NOW - 2 * NOTICE)
    assert await apply_retention(jobs, NOW) == 0
    assert await library.exists(document_id)


async def test_handles_every_organization_and_leaves_the_rest(
    library: Library, elsewhere: Library, jobs: JobContext
) -> None:
    due = [await under(each, ARCHIVE) for each in (library, elsewhere)]
    recent = await under(library, ARCHIVE, NOW)
    free = await library.document(await library.person())
    assert await apply_retention(jobs, NOW) == 2
    statuses = {each: (await library.reload(each)).status for each in (*due, recent, free)}
    assert statuses == {due[0]: "archived", due[1]: "archived", recent: "draft", free: "draft"}
