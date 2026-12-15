"""The nightly check of every hash chain (SECURITY §13, D-098).

Detection itself is tested on tampered events in `tests/shared/audit/test_chain.py`. Here the heads
are moved, which the application's role may do.
"""

import logging
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.audit.services.verification import VERIFICATION_JOB, verify_chains
from app.modules.audit.tests.conftest import MODULES
from app.modules.audit.tests.factories import AuditRecords
from app.shared.models.audit import (
    ActorType,
    AuditChainHead,
    AuditEvent,
    SecurityEvent,
    SecurityEventType,
)
from app.shared.services.audit.chain import chain_ids
from app.shared.services.jobs import JobContext
from tests.support.jobs import job_sessions


async def _move_head(session: AsyncSession, chain_id: uuid.UUID, by: int) -> int:
    """Moves where the chain says it ends; where it really does."""
    statement = select(AuditChainHead.last_seq).where(AuditChainHead.chain_id == chain_id)
    last_seq = (await session.execute(statement)).scalar_one()
    moved = update(AuditChainHead).where(AuditChainHead.chain_id == chain_id)
    await session.execute(moved.values(last_seq=last_seq + by))
    await session.commit()
    return last_seq


async def _breaks(session: AsyncSession) -> list[SecurityEvent]:
    statement = select(SecurityEvent).where(
        SecurityEvent.event_type == SecurityEventType.HASH_CHAIN_BREAK
    )
    return list((await session.execute(statement)).scalars())


@pytest.fixture
def context(settings: Settings, db_session: AsyncSession) -> JobContext:
    return JobContext(job_sessions(db_session), build_registry(MODULES), settings)


async def test_runs_every_night_and_reports_nothing_of_intact_chains(
    context: JobContext, db_session: AsyncSession, org_a: AuditRecords, org_b: AuditRecords
) -> None:
    job = context.registry.scheduled_jobs["audit.verify_chains"]
    assert job is VERIFICATION_JOB
    assert job.every == timedelta(hours=24)
    chains = await chain_ids(db_session)
    assert {org_a.organization_id, org_b.organization_id} <= set(chains)
    await db_session.commit()
    assert await job.run(context) == len(chains)
    assert await _breaks(db_session) == []


async def test_a_broken_chain_raises_the_alarm(
    context: JobContext,
    db_session: AsyncSession,
    org_a: AuditRecords,
    org_b: AuditRecords,
    caplog: pytest.LogCaptureFixture,
) -> None:
    ends_at = await _move_head(db_session, org_a.organization_id, by=5)
    with caplog.at_level(logging.CRITICAL, "ems.security"):
        await verify_chains(context)
    (event,) = await _breaks(db_session)
    assert (event.severity, event.organization_id) == ("critical", org_a.organization_id)
    assert event.details == {"chain_id": str(org_a.organization_id), "broken_at": ends_at + 1}
    recorded = await db_session.get_one(AuditEvent, event.audit_event_id)
    assert recorded.actor_type == ActorType.SYSTEM
    assert "audit chain broken" in caplog.messages


async def test_a_chain_that_takes_no_event_is_logged_and_hides_no_other(
    context: JobContext,
    db_session: AsyncSession,
    org_a: AuditRecords,
    org_b: AuditRecords,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """With its head moved back, a chain's next event has the number of one it already has."""
    first, second = sorted((org_a.organization_id, org_b.organization_id))
    await _move_head(db_session, first, by=-1)
    await _move_head(db_session, second, by=5)
    with caplog.at_level(logging.ERROR, "ems.security"):
        await verify_chains(context)
    assert [event.organization_id for event in await _breaks(db_session)] == [second]
    logged = [(r.getMessage(), getattr(r, "chain_id", None)) for r in caplog.records]
    assert ("audit chain broken", str(first)) in logged
    assert ("audit chain not checked", str(first)) in logged
    assert ("audit chain broken", str(second)) in logged
