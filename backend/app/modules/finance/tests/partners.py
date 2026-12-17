"""What the ledger knows of another module's record, for that module's tests (D-057)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.models import FinancePartner


async def partner_of(
    session: AsyncSession, source_type: str, source_id: uuid.UUID
) -> FinancePartner:
    """The one partner kept for this record."""
    statement = select(FinancePartner).where(
        FinancePartner.source_type == source_type, FinancePartner.source_id == source_id
    )
    return (await session.execute(statement.execution_options(populate_existing=True))).scalar_one()
