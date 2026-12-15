"""Fiscal years and their periods (ACCOUNTING_RULES §10, D-095).

A year is its start year and the month the organization's fiscal year starts in: twelve monthly
periods. Locking a period stops posting into it until someone unlocks it; both are step-up actions
and audited. Closing a year for good comes with the year-end close (Phase 7).
"""

import uuid
from collections import defaultdict
from collections.abc import Collection
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.enums import PeriodStatus
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import AccountingPeriod, FiscalYear
from app.modules.finance.models.fiscal import PERIODS_PER_YEAR
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.journals import (
    AccountingPeriodRead,
    FiscalYearCreate,
    FiscalYearRead,
)
from app.modules.finance.services.common import FinanceService
from app.modules.organizations.interface import Organization
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.services.audit.events import record_event
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


def month_starts(start_year: int, start_month: int) -> list[date]:
    """The first day of each of the year's months, and of the month after them."""
    months = range(start_month - 1, start_month + PERIODS_PER_YEAR)
    return [date(start_year + month // 12, month % 12 + 1, 1) for month in months]


class FiscalYearService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.years = RecordRepository(session, FiscalYear, self.organization_id)
        self.periods = RecordRepository(session, AccountingPeriod, self.organization_id)

    async def page(self, query: ListQuery) -> Page[FiscalYear]:
        return await self.years.page(query)

    async def get(self, year_id: uuid.UUID) -> FiscalYear:
        return found(await self.years.get(year_id))

    async def create(self, payload: FiscalYearCreate) -> FiscalYear:
        await self.one_at_a_time("fiscal_years")
        organization = await self.session.get_one(Organization, self.organization_id)
        starts = month_starts(payload.start_year, organization.fiscal_year_start_month)
        last_day = starts[-1] - timedelta(days=1)
        if await self.years.any(
            FiscalYear.start_date <= last_day, FiscalYear.end_date >= starts[0]
        ):
            raise finance_error(FinanceError.FISCAL_YEAR_OVERLAPS)
        year = FiscalYear(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            name=f"FY{payload.start_year}",
            start_date=starts[0],
            end_date=last_day,
        )
        self.session.add(year)
        await self.session.flush()  # Before its periods, which refer to it.
        self.session.add_all(
            AccountingPeriod(
                organization_id=self.organization_id,
                fiscal_year_id=year.id,
                period_no=number,
                start_date=first,
                end_date=following - timedelta(days=1),
            )
            for number, (first, following) in enumerate(pairwise(starts), start=1)
        )
        await self.session.commit()
        await self.session.refresh(year)
        return year

    async def delete(self, year_id: uuid.UUID) -> None:
        """Only while no entry was posted into it and every period is open: deleting a locked one
        and making it again would unlock it."""
        await self.one_at_a_time("fiscal_years")
        year = found(await self.years.get(year_id, lock=True))
        of_year = AccountingPeriod.fiscal_year_id == year_id
        if await self.periods.any(of_year, AccountingPeriod.status != PeriodStatus.OPEN):
            raise AppError(ErrorCode.PERIOD_LOCKED)
        await delete_unreferenced(self.session, year)
        await self.session.commit()

    async def lock(self, period_id: uuid.UUID, version: int) -> AccountingPeriod:
        """Waits for the postings into it that have started."""
        return await self._switch(period_id, version, PeriodStatus.OPEN, PeriodStatus.LOCKED)

    async def unlock(self, period_id: uuid.UUID, version: int) -> AccountingPeriod:
        return await self._switch(period_id, version, PeriodStatus.LOCKED, PeriodStatus.OPEN)

    async def _switch(
        self, period_id: uuid.UUID, version: int, source: PeriodStatus, target: PeriodStatus
    ) -> AccountingPeriod:
        period = found(await self.periods.get(period_id, lock=True))
        ensure_version(period.version, version)
        if period.status != source:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        locks = target is PeriodStatus.LOCKED
        period.status = target
        period.locked_at = datetime.now(UTC) if locks else None
        period.locked_by_id = self.user_id if locks else None
        record_event(
            self.session,
            f"finance.accounting_period.{'locked' if locks else 'unlocked'}",
            organization_id=self.organization_id,
            entity_type="finance.accounting_period",
            entity_id=period.id,
            details={"start_date": period.start_date},
        )
        await self.session.commit()
        await self.session.refresh(period)
        return period

    async def read(self, years: Collection[FiscalYear]) -> list[FiscalYearRead]:
        ids = [year.id for year in years]
        statement = (
            select(AccountingPeriod)
            .where(
                AccountingPeriod.organization_id == self.organization_id,
                AccountingPeriod.fiscal_year_id.in_(ids),
            )
            .order_by(AccountingPeriod.start_date)
        )
        by_year = defaultdict(list)
        for period in (await self.session.execute(statement)).scalars():
            by_year[period.fiscal_year_id].append(period)
        people = await self._lockers([each for periods in by_year.values() for each in periods])
        return [
            FiscalYearRead(
                id=year.id,
                name=year.name,
                start_date=year.start_date,
                end_date=year.end_date,
                periods=[period_read(each, people) for each in by_year[year.id]],
                created_at=year.created_at,
            )
            for year in years
        ]

    async def read_period(self, period: AccountingPeriod) -> AccountingPeriodRead:
        return period_read(period, await self._lockers([period]))

    async def _lockers(self, periods: Collection[AccountingPeriod]) -> dict[uuid.UUID, UserSummary]:
        ids = {each.locked_by_id for each in periods if each.locked_by_id is not None}
        return dict(await user_summaries(self.session, ids))


def period_read(
    period: AccountingPeriod, people: dict[uuid.UUID, UserSummary]
) -> AccountingPeriodRead:
    return AccountingPeriodRead(
        id=period.id,
        period_no=period.period_no,
        start_date=period.start_date,
        end_date=period.end_date,
        status=PeriodStatus(period.status),
        locked_at=period.locked_at,
        locked_by=people.get(period.locked_by_id) if period.locked_by_id else None,
        version=period.version,
    )
