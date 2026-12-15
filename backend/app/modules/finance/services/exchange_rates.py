"""Exchange rates (ACCOUNTING_RULES §7, D-095): what a currency is worth in the base currency, day
by day. Posting uses the entry date's rate, and is refused without one."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.models import ExchangeRate
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.journals import ExchangeRateCreate, ExchangeRateUpdate
from app.modules.finance.services.common import (
    FinanceService,
    currency_problem,
    invalid,
    problem,
)
from app.modules.organizations.interface import Organization
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version

_CONSTRAINTS: Final = {"uq_exchange_rates_organization_id_currency_code_rate_date": "rate_date"}


class ExchangeRateService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.rates = RecordRepository(session, ExchangeRate, self.organization_id)

    async def page(self, query: ListQuery) -> Page[ExchangeRate]:
        return await self.rates.page(query)

    async def get(self, rate_id: uuid.UUID) -> ExchangeRate:
        return found(await self.rates.get(rate_id))

    async def create(self, payload: ExchangeRateCreate) -> ExchangeRate:
        organization = await self.session.get_one(Organization, self.organization_id)
        is_base = payload.currency_code == organization.base_currency_code
        invalid(
            problem("currency_code", FieldErrorCode.INVALID_CHOICE, "rate_of_base")
            if is_base
            else await currency_problem(self.session, payload.currency_code)
        )
        rate = ExchangeRate(organization_id=self.organization_id, **payload.model_dump())
        async with guarded_write(self.session, _CONSTRAINTS):
            self.session.add(rate)
        return await self._committed(rate)

    async def update(self, rate_id: uuid.UUID, payload: ExchangeRateUpdate) -> ExchangeRate:
        rate = await self.get(rate_id)
        ensure_version(rate.version, payload.version)
        apply(rate, payload.changes())
        return await self._committed(rate)

    async def delete(self, rate_id: uuid.UUID) -> None:
        """Entries already posted keep the rate. A draft of that day then has none to post at."""
        await delete_unreferenced(self.session, await self.get(rate_id))
        await self.session.commit()

    async def _committed(self, rate: ExchangeRate) -> ExchangeRate:
        await self.session.commit()
        await self.session.refresh(rate)
        return rate
