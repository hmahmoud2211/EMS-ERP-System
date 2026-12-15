"""Taking document numbers in the document's own transaction (D-029, D-088)."""

import asyncio
import uuid
from datetime import date

import pytest
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.modules.access.tests.factories import AccessRecords
from app.modules.organizations.interface import Organization
from app.modules.organizations.tests.factories import OrganizationFactory
from app.modules.settings.interface import allocate_number
from app.modules.settings.models import DocumentSequence, DocumentSequenceCounter
from app.modules.settings.tests.numbering import INVOICE, REQUEST, VOUCHER
from app.shared.services.numbering import DocumentType, ResetPolicy

DAY = date(2026, 3, 9)


async def _take(session: AsyncSession, organization_id: uuid.UUID, on: date = DAY) -> str:
    return await allocate_number(session, REQUEST, organization_id, on)


async def _own_format(
    session: AsyncSession, organization_id: uuid.UUID, prefix: str, reset: ResetPolicy
) -> None:
    session.add(
        DocumentSequence(
            organization_id=organization_id,
            document_type=REQUEST.code,
            prefix=prefix,
            padding=3,
            reset_policy=reset,
        )
    )
    await session.flush()


async def test_numbers_follow_each_other_in_the_default_format(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    taken = [await _take(db_session, org_a.organization_id) for _ in range(3)]
    assert taken == ["TR-2026-0001", "TR-2026-0002", "TR-2026-0003"]


async def test_the_organizations_own_format_applies(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    await _own_format(db_session, org_a.organization_id, "R/{MM}/", ResetPolicy.NEVER)
    assert await _take(db_session, org_a.organization_id) == "R/03/001"


async def test_each_organization_counts_on_its_own(
    db_session: AsyncSession, org_a: AccessRecords, org_b: AccessRecords
) -> None:
    await _take(db_session, org_a.organization_id)
    assert await _take(db_session, org_b.organization_id) == "TR-2026-0001"
    assert await allocate_number(db_session, INVOICE, org_a.organization_id, DAY) == "TI-000001"


async def test_a_yearly_counter_restarts_on_the_first_of_january(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    organization_id = org_a.organization_id
    assert await _take(db_session, organization_id, date(2026, 12, 31)) == "TR-2026-0001"
    assert await _take(db_session, organization_id, date(2027, 1, 1)) == "TR-2027-0001"
    assert await _take(db_session, organization_id, date(2026, 12, 31)) == "TR-2026-0002"


async def test_a_fiscal_year_counter_restarts_with_the_organizations_fiscal_year(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    organization_id = org_a.organization_id
    await db_session.execute(
        update(Organization)
        .where(Organization.id == organization_id)
        .values(fiscal_year_start_month=7)
    )
    await _own_format(db_session, organization_id, "FY{FY}-", ResetPolicy.FISCAL_YEAR)

    assert await _take(db_session, organization_id, date(2026, 6, 30)) == "FY2025-001"
    assert await _take(db_session, organization_id, date(2026, 7, 1)) == "FY2026-001"
    assert await _take(db_session, organization_id, date(2027, 6, 30)) == "FY2026-002"


async def test_a_counter_that_never_restarts_runs_across_years(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    organization_id = org_a.organization_id
    assert await allocate_number(db_session, INVOICE, organization_id, date(2026, 12, 31)) == (
        "TI-000001"
    )
    assert await allocate_number(db_session, INVOICE, organization_id, date(2027, 1, 1)) == (
        "TI-000002"
    )


async def test_each_series_counts_on_its_own(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    async def take(series: str, on: date = DAY) -> str:
        return await allocate_number(db_session, VOUCHER, org_a.organization_id, on, series)

    assert [await take("GEN"), await take("BANK"), await take("GEN")] == [
        "GEN-2026-0001",
        "BANK-2026-0001",
        "GEN-2026-0002",
    ]
    assert await take("GEN", date(2027, 1, 1)) == "GEN-2027-0001"


@pytest.mark.parametrize(("document_type", "series"), [(VOUCHER, ""), (INVOICE, "GEN")])
async def test_a_series_is_named_exactly_where_there_are_some(
    db_session: AsyncSession, org_a: AccessRecords, document_type: DocumentType, series: str
) -> None:
    with pytest.raises(ValueError, match="by series"):
        await allocate_number(db_session, document_type, org_a.organization_id, DAY, series)


async def test_a_rolled_back_document_gives_its_number_back(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    organization_id = org_a.organization_id
    async with db_session.begin_nested() as document:
        assert await _take(db_session, organization_id) == "TR-2026-0001"
        await document.rollback()
    assert await _take(db_session, organization_id) == "TR-2026-0001"


async def test_concurrent_documents_wait_for_each_other_and_skip_no_number(
    db_engine: AsyncEngine,
) -> None:
    """Real commits on two connections: the counter row is locked until the first one ends."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    async with factory() as setup:
        organization = await OrganizationFactory().create(setup, code=f"N{uuid.uuid7().hex[-8:]}")
        await setup.commit()
    organization_id = organization.id
    try:
        async with factory() as first, factory() as second:
            assert await _take(first, organization_id) == "TR-2026-0001"
            waiting = asyncio.create_task(_take(second, organization_id))
            await asyncio.sleep(0.3)
            assert not waiting.done()
            await first.rollback()
            assert await waiting == "TR-2026-0001"
            await second.commit()

        async with factory() as first, factory() as second:
            assert await _take(first, organization_id) == "TR-2026-0002"
            waiting = asyncio.create_task(_take(second, organization_id))
            await asyncio.sleep(0.3)
            assert not waiting.done()
            await first.commit()
            assert await waiting == "TR-2026-0003"
            await second.commit()
    finally:
        async with factory() as cleanup:
            await cleanup.execute(
                delete(DocumentSequenceCounter).where(
                    DocumentSequenceCounter.organization_id == organization_id
                )
            )
            # Its audit events stay: the trail is append-only.
            await cleanup.execute(delete(Organization).where(Organization.id == organization_id))
            await cleanup.commit()
