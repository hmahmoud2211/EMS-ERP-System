"""Document sequences and their counters (DATABASE_SCHEMA §7, D-088). Repositories never commit."""

import uuid
from collections import defaultdict

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import DocumentSequence, DocumentSequenceCounter, Organization

Counter = DocumentSequenceCounter
_KEY = [Counter.organization_id, Counter.document_type, Counter.series, Counter.period]


class SequenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def calendar(self, organization_id: uuid.UUID) -> tuple[int, str]:
        """The organization's first fiscal month and its time zone."""
        statement = select(Organization.fiscal_year_start_month, Organization.timezone).where(
            Organization.id == organization_id
        )
        month, zone = (await self.session.execute(statement)).one()
        return month, zone

    async def formats(self, organization_id: uuid.UUID) -> dict[str, DocumentSequence]:
        statement = select(DocumentSequence).where(
            DocumentSequence.organization_id == organization_id
        )
        return {row.document_type: row for row in await self.session.scalars(statement)}

    async def format(
        self, organization_id: uuid.UUID, document_type: str, *, lock: bool = False
    ) -> DocumentSequence | None:
        statement = select(DocumentSequence).where(
            DocumentSequence.organization_id == organization_id,
            DocumentSequence.document_type == document_type,
        )
        if lock:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def last_values(
        self, organization_id: uuid.UUID
    ) -> dict[tuple[str, str], dict[str, int]]:
        """The last number issued in each series, by document type and period."""
        statement = (
            select(Counter.document_type, Counter.period, Counter.series, Counter.last_value)
            .where(Counter.organization_id == organization_id)
            .order_by(Counter.series)
        )
        values: dict[tuple[str, str], dict[str, int]] = defaultdict(dict)
        for row in await self.session.execute(statement):
            values[row.document_type, row.period][row.series] = row.last_value
        return values

    async def any_issued(self, organization_id: uuid.UUID, document_type: str) -> bool:
        issued = exists().where(
            Counter.organization_id == organization_id,
            Counter.document_type == document_type,
            Counter.last_value > 0,
        )
        return bool(await self.session.scalar(select(issued)))

    async def take_next(
        self, organization_id: uuid.UUID, document_type: str, series: str, period: str
    ) -> int:
        """Increments the period's counter and returns the new value.

        The row stays locked until the caller's transaction ends: concurrent allocations wait, and
        a rollback returns the number.
        """
        statement = (
            insert(Counter)
            .values(
                id=uuid.uuid7(),
                organization_id=organization_id,
                document_type=document_type,
                series=series,
                period=period,
                last_value=1,
            )
            .on_conflict_do_update(
                index_elements=_KEY,
                set_={"last_value": Counter.last_value + 1, "updated_at": func.now()},
            )
            .returning(Counter.last_value)
        )
        value: int = (await self.session.execute(statement)).scalar_one()
        return value

    async def locked_counter(
        self, organization_id: uuid.UUID, document_type: str, series: str, period: str
    ) -> DocumentSequenceCounter:
        """The period's counter, created at 0 if it has issued nothing yet, and locked."""
        await self.session.execute(
            insert(Counter)
            .values(
                id=uuid.uuid7(),
                organization_id=organization_id,
                document_type=document_type,
                series=series,
                period=period,
                last_value=0,
            )
            .on_conflict_do_nothing(index_elements=_KEY)
        )
        statement = (
            select(Counter)
            .where(
                Counter.organization_id == organization_id,
                Counter.document_type == document_type,
                Counter.series == series,
                Counter.period == period,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()
