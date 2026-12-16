"""Reminders before a contract, a probation, or a certificate ends: once per last day, and only of
what is still undecided (D-101)."""

import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.employees.events import (
    CERTIFICATION_EXPIRING,
    CONTRACT_ENDING,
    PROBATION_ENDING,
)
from app.modules.employees.models import Certification, EmploymentContract
from app.modules.employees.services import reminders
from app.modules.employees.services.reminders import REMINDER_JOB, remind_of_last_days
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords
from app.shared.models.outbox import OutboxEvent
from app.shared.services.jobs import JobContext
from tests.support.jobs import job_sessions

TODAY = date(2026, 12, 16)
YEAR = timedelta(days=365)
type Change = Callable[..., Awaitable[None]]


@pytest.fixture
def jobs(db_session: AsyncSession, settings: Settings) -> JobContext:
    return JobContext(job_sessions(db_session), build_registry(("employees",)), settings)


@pytest.fixture
def contract(db_session: AsyncSession, profile_a: ProfileRecords) -> Change:
    return _change(db_session, EmploymentContract, profile_a.contract_id)


@pytest.fixture
def certificate(db_session: AsyncSession, profile_a: ProfileRecords) -> Change:
    return _change(db_session, Certification, profile_a.certification_id)


def _change(session: AsyncSession, model: Any, record_id: uuid.UUID) -> Change:
    async def change(**values: Any) -> None:
        await session.execute(update(model).where(model.id == record_id).values(**values))
        await session.commit()

    return change


async def _told(session: AsyncSession) -> list[tuple[str, uuid.UUID, str]]:
    """What was reminded of: the kind, the record, and the day."""
    kinds = [kind.name for kind in (CONTRACT_ENDING, PROBATION_ENDING, CERTIFICATION_EXPIRING)]
    statement = select(OutboxEvent).where(OutboxEvent.event_type.in_(kinds))
    rows = (await session.execute(statement.order_by(OutboxEvent.id))).scalars()
    return [(row.event_type, row.aggregate_id, row.payload["last_day"]) for row in rows]


async def test_nobody_is_reminded_of_what_has_no_last_day(
    jobs: JobContext, profile_a: ProfileRecords
) -> None:
    assert await remind_of_last_days(jobs, TODAY) == 0


async def test_each_kind_is_reminded_of_once_from_its_day(
    jobs: JobContext,
    db_session: AsyncSession,
    profile_a: ProfileRecords,
    contract: Change,
    certificate: Change,
) -> None:
    ends, probation, expires = (TODAY + timedelta(days=days) for days in (30, 31, 32))
    await contract(ends_on=ends, probation_ends_on=probation - timedelta(days=1))
    await contract(ends_on=ends + timedelta(days=3), probation_ends_on=probation)
    await certificate(expires_on=expires)
    ends += timedelta(days=3)

    days = [TODAY + timedelta(days=offset) for offset in range(5)]
    assert [await remind_of_last_days(jobs, day) for day in days] == [0, 1, 1, 1, 0]
    assert await _told(db_session) == [
        (PROBATION_ENDING.name, profile_a.contract_id, probation.isoformat()),
        (CERTIFICATION_EXPIRING.name, profile_a.certification_id, expires.isoformat()),
        (CONTRACT_ENDING.name, profile_a.contract_id, ends.isoformat()),
    ]


async def test_each_record_says_how_long_before(
    jobs: JobContext, contract: Change, certificate: Change
) -> None:
    last = TODAY + timedelta(days=90)
    await contract(ends_on=last, remind_days_before=90)
    await certificate(expires_on=last, remind_days_before=0)
    assert await remind_of_last_days(jobs, TODAY - timedelta(days=1)) == 0
    assert await remind_of_last_days(jobs, TODAY) == 1
    assert await remind_of_last_days(jobs, last - timedelta(days=1)) == 0
    assert await remind_of_last_days(jobs, last) == 1


async def test_a_new_last_day_is_a_new_reminder(
    jobs: JobContext, db_session: AsyncSession, certificate: Change
) -> None:
    await certificate(expires_on=TODAY)
    await remind_of_last_days(jobs, TODAY)
    await certificate(expires_on=TODAY + YEAR)
    assert await remind_of_last_days(jobs, TODAY) == 0
    assert await remind_of_last_days(jobs, TODAY + YEAR) == 1
    assert [day for _, _, day in await _told(db_session)] == ["2026-12-16", "2027-12-16"]


async def test_one_already_over_is_not(
    jobs: JobContext, contract: Change, certificate: Change
) -> None:
    """Such as one entered for the record, long after."""
    yesterday = TODAY - timedelta(days=1)
    await contract(ends_on=yesterday, probation_ends_on=yesterday)
    await certificate(expires_on=yesterday)
    assert await remind_of_last_days(jobs, TODAY) == 0


@pytest.mark.parametrize(("status", "reminded"), [("suspended", 3), ("left", 0)])
async def test_only_of_somebody_still_employed(
    jobs: JobContext,
    db_session: AsyncSession,
    profile_a: ProfileRecords,
    contract: Change,
    certificate: Change,
    status: str,
    reminded: int,
) -> None:
    await contract(ends_on=TODAY, probation_ends_on=TODAY)
    await certificate(expires_on=TODAY)
    left_on = TODAY if status == "left" else None
    await set_status(db_session, profile_a.colleague_id, status, left_on=left_on)
    assert await remind_of_last_days(jobs, TODAY) == reminded


async def test_a_contract_ended_early_is_decided(jobs: JobContext, contract: Change) -> None:
    await contract(ends_on=TODAY, probation_ends_on=TODAY, ended_on=TODAY)
    assert await remind_of_last_days(jobs, TODAY) == 0


async def test_a_contract_that_another_follows_is_decided(
    jobs: JobContext,
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    contract: Change,
) -> None:
    """The next one's probation still has to be. Somebody else's contract decides nothing."""
    await contract(ends_on=TODAY)
    owner = {
        "organization_id": profile_a.organization_id,
        "employment_type_id": profile_a.employment_type_id,
        "starts_on": TODAY + timedelta(days=1),
        "probation_ends_on": TODAY + timedelta(days=30),
    }
    await factories.contracts.create(db_session, employee_id=profile_a.employee_id, **owner)
    await db_session.commit()
    assert await remind_of_last_days(jobs, TODAY) == 2
    await contract(end_reminded_for=None)
    await factories.contracts.create(db_session, employee_id=profile_a.colleague_id, **owner)
    await db_session.commit()
    assert await remind_of_last_days(jobs, TODAY) == 1


async def test_it_is_no_change_of_the_record(
    jobs: JobContext, db_session: AsyncSession, profile_a: ProfileRecords, certificate: Change
) -> None:
    """Whoever is editing the record keeps the version they read."""
    await certificate(expires_on=TODAY, updated_at=datetime(2026, 1, 4, tzinfo=UTC))

    async def state() -> Any:
        model = Certification
        columns = select(model.version, model.updated_at).where(
            model.id == profile_a.certification_id
        )
        return (await db_session.execute(columns)).one()

    before = await state()
    assert await remind_of_last_days(jobs, TODAY) == 1
    assert await state() == before


async def test_works_through_every_batch_of_every_organization(
    jobs: JobContext,
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reminders, "BATCH_SIZE", 2)
    for records, count in ((profile_a, 2), (profile_b, 3)):
        for _ in range(count):
            await factories.certifications.create(
                db_session,
                organization_id=records.organization_id,
                employee_id=records.employee_id,
                expires_on=TODAY,
            )
    await db_session.commit()
    assert await remind_of_last_days(jobs, TODAY) == 5
    assert await remind_of_last_days(jobs, TODAY) == 0
    rows = (await db_session.execute(select(OutboxEvent.organization_id))).scalars().all()
    assert (rows.count(profile_a.organization_id), rows.count(profile_b.organization_id)) == (2, 3)


def test_the_worker_runs_it_every_day() -> None:
    jobs = build_registry(("employees",)).scheduled_jobs
    assert jobs["employees.remind_of_last_days"] is REMINDER_JOB
    assert REMINDER_JOB.every == timedelta(days=1)
