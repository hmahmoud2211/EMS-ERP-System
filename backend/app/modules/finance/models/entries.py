"""Journal entries and their lines: the ledger (DATABASE_SCHEMA §14, ACCOUNTING_RULES §1).

Triggers of the migration hold the ledger's rules even against code that skips the services:

- An entry is inserted as a draft. Posting one needs at least two lines, each with its side in the
  base currency, and equal totals (I-1).
- A posted entry changes in one way: to `reversed`. Its lines never change, and only drafts are
  deleted (I-4).
"""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.finance.enums import EntryStatus
from app.modules.finance.models.dimensions import SOURCE_TYPE_LENGTH
from app.modules.finance.models.journals import MONEY, RATE
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin
from app.shared.services.approvables import ENTITY_TYPE_PATTERN
from app.shared.services.postings import CODE_MAX_LENGTH

DESCRIPTION_MAX_LENGTH: Final = 500
LINE_DESCRIPTION_MAX_LENGTH: Final = 300


class JournalEntry(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "journal_entries"
    __audit__ = AuditPolicy("finance.journal_entry")

    journal_id: Mapped[uuid.UUID]
    # Taken when it is posted, so drafts use up no numbers (I-10).
    number: Mapped[str | None] = mapped_column(String(80))
    entry_date: Mapped[date]
    accounting_period_id: Mapped[uuid.UUID | None]
    status: Mapped[str] = mapped_column(String(20), server_default=EntryStatus.DRAFT.value)
    description: Mapped[str] = mapped_column(String(DESCRIPTION_MAX_LENGTH))
    posting_kind: Mapped[str] = mapped_column(String(CODE_MAX_LENGTH))
    # The other module's document it was posted for, `<module>.<entity>` and its id.
    source_type: Mapped[str | None] = mapped_column(String(SOURCE_TYPE_LENGTH))
    source_id: Mapped[uuid.UUID | None]
    # The entry that this one undoes.
    reversal_of_id: Mapped[uuid.UUID | None]
    # Its debits, which are its credits too, in the base currency. Set when it is posted.
    total: Mapped[Decimal | None] = mapped_column(MONEY)
    # Null: the system.
    prepared_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    posted_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    posted_at: Mapped[datetime | None]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        same_organization("journal_id", "journals"),
        same_organization("accounting_period_id", "accounting_periods"),
        same_organization("reversal_of_id", "journal_entries"),
        # One posted entry per source and kind (I-6). A reversed one makes room for its correction.
        Index(
            "uq_journal_entries_posting",
            "organization_id",
            "source_type",
            "source_id",
            "posting_kind",
            unique=True,
            postgresql_where=text("status = 'posted' AND source_id IS NOT NULL"),
        ),
        # An entry is reversed once.
        Index(
            "uq_journal_entries_reversal_of",
            "organization_id",
            "reversal_of_id",
            unique=True,
            postgresql_where=text("reversal_of_id IS NOT NULL"),
        ),
        Index(None, "organization_id", "entry_date"),
        Index(None, "organization_id", "journal_id"),
        Index(None, "organization_id", "accounting_period_id"),
        enum_check("status", EntryStatus),
        CheckConstraint("(source_type IS NULL) = (source_id IS NULL)", name="source_complete"),
        CheckConstraint(f"source_type ~ '{ENTITY_TYPE_PATTERN}'", name="source_type_format"),
        CheckConstraint(
            "CASE WHEN status = 'draft' THEN"
            " num_nonnulls(number, accounting_period_id, total, posted_at, posted_by_id) = 0"
            " ELSE num_nulls(number, accounting_period_id, total, posted_at) = 0 END",
            name="posted_is_complete",
        ),
    )


class JournalLine(UuidPrimaryKeyMixin, TenantMixin, Base):
    """One side of an entry. `debit` and `credit` are in the base currency, at `exchange_rate`;
    posting the entry sets all three."""

    __tablename__ = "journal_lines"

    journal_entry_id: Mapped[uuid.UUID]
    line_no: Mapped[int] = mapped_column(SmallInteger)
    account_id: Mapped[uuid.UUID]
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # Positive: a debit. Negative: a credit.
    amount_currency: Mapped[Decimal] = mapped_column(MONEY)
    exchange_rate: Mapped[Decimal | None] = mapped_column(RATE)
    debit: Mapped[Decimal | None] = mapped_column(MONEY)
    credit: Mapped[Decimal | None] = mapped_column(MONEY)
    cost_center_id: Mapped[uuid.UUID | None]
    analytic_account_id: Mapped[uuid.UUID | None]
    finance_partner_id: Mapped[uuid.UUID | None]
    description: Mapped[str | None] = mapped_column(String(LINE_DESCRIPTION_MAX_LENGTH))

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "journal_entry_id", "line_no"),
        same_organization("journal_entry_id", "journal_entries", ondelete="CASCADE"),
        same_organization("account_id", "accounts"),
        same_organization("cost_center_id", "cost_centers"),
        same_organization("analytic_account_id", "analytic_accounts"),
        same_organization("finance_partner_id", "finance_partners"),
        Index(None, "organization_id", "account_id"),
        Index(None, "organization_id", "cost_center_id"),
        Index(None, "organization_id", "analytic_account_id"),
        Index(None, "organization_id", "finance_partner_id"),
        CheckConstraint("amount_currency <> 0", name="amount_not_zero"),
        CheckConstraint("exchange_rate > 0", name="rate_positive"),
        # One side, the one `amount_currency` says. Either may be zero, as converting a small
        # amount can round it away (I-2).
        CheckConstraint(
            "num_nulls(exchange_rate, debit, credit) = 3 OR"
            " (num_nulls(exchange_rate, debit, credit) = 0 AND debit >= 0 AND credit >= 0"
            " AND CASE WHEN amount_currency > 0 THEN credit = 0 ELSE debit = 0 END)",
            name="one_side",
        ),
    )
