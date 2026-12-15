"""Analytic accounts and finance partners (D-095): other modules' records, as the ledger knows
them. Their modules keep them up to date through `interface.py`; people only read them here."""

import uuid
from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.enums import PartnerKind
from app.modules.finance.models import AnalyticAccount, FinancePartner, SourcedRecord
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.services.common import FinanceService
from app.modules.finance.services.source_postings import SourceRef
from app.modules.organizations.interface import RecordStatus
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named


class DimensionService(FinanceService):
    async def analytic_accounts(self, query: ListQuery) -> Page[AnalyticAccount]:
        repository = RecordRepository(self.session, AnalyticAccount, self.organization_id)
        return await repository.page(query)

    async def partners(self, query: ListQuery) -> Page[FinancePartner]:
        repository = RecordRepository(self.session, FinancePartner, self.organization_id)
        return await repository.page(query)


async def keep_analytic_account(
    session: AsyncSession, organization_id: uuid.UUID, source: SourceRef, values: dict[str, Any]
) -> uuid.UUID:
    """Creates the source's record, or brings it up to date. The caller commits."""
    repository = RecordRepository(session, AnalyticAccount, organization_id)
    await _take_turns(session, source)
    record = await repository.one(*_of(AnalyticAccount, source), lock=True)
    if record is None:
        record = AnalyticAccount(id=uuid.uuid7(), organization_id=organization_id)
    return await _keep(session, record, source, values)


async def keep_partner(
    session: AsyncSession,
    organization_id: uuid.UUID,
    kind: PartnerKind,
    source: SourceRef,
    values: dict[str, Any],
) -> uuid.UUID:
    """Creates the source's partner of this kind, or brings it up to date. The caller commits."""
    repository = RecordRepository(session, FinancePartner, organization_id)
    await _take_turns(session, source)
    of_kind = FinancePartner.partner_kind == kind
    record = await repository.one(*_of(FinancePartner, source), of_kind, lock=True)
    if record is None:
        record = FinancePartner(id=uuid.uuid7(), organization_id=organization_id, partner_kind=kind)
    return await _keep(session, record, source, values)


async def _take_turns(session: AsyncSession, source: SourceRef) -> None:
    """Of two first calls for one source, the second finds the first one's record."""
    await lock_for_transaction(session, f"finance.source:{source.entity_type}", source.id)


def _of(model: type[SourcedRecord], source: SourceRef) -> tuple[ColumnElement[bool], ...]:
    return model.source_type == source.entity_type, model.source_id == source.id


async def _keep(
    session: AsyncSession, record: SourcedRecord, source: SourceRef, values: dict[str, Any]
) -> uuid.UUID:
    ensure_named(values, "name_en", "name_ar")
    status = RecordStatus.ACTIVE if values["status"] else RecordStatus.INACTIVE
    of_source = {"source_type": source.entity_type, "source_id": source.id}
    apply(record, values | of_source | {"status": status})
    session.add(record)
    await session.flush()
    return record.id
