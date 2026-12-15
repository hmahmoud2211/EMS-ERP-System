"""Renewal reminders: once per expiry date, from `remind_days_before` it (D-092)."""

import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.modules.documents.enums import DocumentStatus
from app.modules.documents.events import EXPIRING
from app.modules.documents.services import expiry
from app.modules.documents.services.expiry import remind_of_expiry
from app.modules.documents.tests.support import Library
from app.shared.models.outbox import OutboxEvent
from app.shared.services.jobs import JobContext

TODAY = date(2026, 12, 15)


async def dates_told(library: Library, document_id: uuid.UUID) -> list[str]:
    statement = select(OutboxEvent.payload).where(
        OutboxEvent.event_type == EXPIRING.name, OutboxEvent.aggregate_id == document_id
    )
    rows = (await library.session.execute(statement.order_by(OutboxEvent.id))).scalars()
    return [payload["expires_on"] for payload in rows]


async def test_reminds_once_from_the_day_it_is_due(library: Library, jobs: JobContext) -> None:
    expires = TODAY + timedelta(days=14)
    document_id = await library.document(
        await library.person(), expires_on=expires, remind_days_before=14
    )
    assert await remind_of_expiry(jobs, TODAY - timedelta(days=1)) == 0
    assert await remind_of_expiry(jobs, TODAY) == 1
    assert await remind_of_expiry(jobs, TODAY + timedelta(days=1)) == 0
    assert await dates_told(library, document_id) == [expires.isoformat()]


async def test_a_new_date_is_a_new_reminder(library: Library, jobs: JobContext) -> None:
    document_id = await library.document(
        await library.person(), expires_on=TODAY, remind_days_before=0
    )
    await remind_of_expiry(jobs, TODAY)
    document = await library.reload(document_id)
    document.expires_on = TODAY + timedelta(days=365)
    await library.session.commit()
    assert await remind_of_expiry(jobs, TODAY) == 0
    assert await remind_of_expiry(jobs, TODAY + timedelta(days=365)) == 1
    assert await dates_told(library, document_id) == ["2026-12-15", "2027-12-15"]


async def test_says_nothing_of_archived_documents_or_those_without_a_date(
    library: Library, jobs: JobContext
) -> None:
    owner = await library.person()
    await library.document(owner, expires_on=TODAY, status=DocumentStatus.ARCHIVED)
    await library.document(owner)
    assert await remind_of_expiry(jobs, TODAY) == 0


async def test_works_through_every_batch(
    library: Library, elsewhere: Library, jobs: JobContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(expiry, "BATCH_SIZE", 2)
    for each in (library, library, elsewhere, elsewhere, elsewhere):
        await each.document(await each.person(), expires_on=TODAY)
    assert await remind_of_expiry(jobs, TODAY) == 5
    assert await remind_of_expiry(jobs, TODAY) == 0
