"""What the ledger has posted as costs (ACCOUNTING_RULES §6, D-137)."""

import uuid
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.enums import AccountSubtype, AccountType, EntryStatus
from app.modules.finance.models import Account, JournalEntry, JournalLine


async def analytic_costs(
    session: AsyncSession, organization_id: uuid.UUID, analytic_account_id: uuid.UUID
) -> Decimal:
    """The costs counted by an analytic account, in the base currency: its expenses, and its work
    in progress until that becomes one. A reversed entry and its reversal cancel out."""
    statement = (
        select(func.coalesce(func.sum(JournalLine.debit - JournalLine.credit), 0))
        .join(JournalEntry, JournalEntry.id == JournalLine.journal_entry_id)
        .join(Account, Account.id == JournalLine.account_id)
        .where(
            JournalLine.organization_id == organization_id,
            JournalLine.analytic_account_id == analytic_account_id,
            JournalEntry.status != EntryStatus.DRAFT,
            or_(
                Account.account_type == AccountType.EXPENSE,
                Account.subtype == AccountSubtype.WORK_IN_PROGRESS,
            ),
        )
    )
    return Decimal((await session.execute(statement)).scalar_one())
