"""Posting for other modules' documents (ACCOUNTING_RULES §3, D-095), behind `interface.py`.

A document is posted once for each kind, however often and from however many transactions it is
asked for (I-6): the posting key's lock makes them take turns, and the second one finds the first
one's entry. Nothing here commits: the entry belongs to the document's own transaction (I-7).
"""

import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.finance.enums import AccountRole, EntryStatus
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import JournalEntry, JournalLine
from app.modules.finance.repositories.entries import EntryRepository, PostingReads
from app.modules.finance.services.line_checks import missing_dimensions
from app.modules.finance.services.posting import PostingService
from app.modules.finance.services.reversal import ReversalService
from app.shared.services.approvables import ENTITY_TYPE_PATTERN
from app.shared.services.locks import lock_for_transaction
from app.shared.services.postings import PostingKind


@dataclass(frozen=True, slots=True)
class SourceRef:
    """The document an entry is for: `SourceRef("procurement.goods_receipt", receipt.id)`."""

    entity_type: str
    id: uuid.UUID

    def __post_init__(self) -> None:
        if re.fullmatch(ENTITY_TYPE_PATTERN, self.entity_type) is None:
            msg = f"Entity type {self.entity_type!r} must be <module>.<entity>"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class PostingLine:
    """A debit (a positive amount) or a credit (a negative one), in its own currency, already
    rounded to that currency's minor units. Make one with `debit` or `credit`."""

    account: AccountRole | uuid.UUID
    amount: Decimal
    currency: str
    cost_center_id: uuid.UUID | None = None
    analytic_account_id: uuid.UUID | None = None
    finance_partner_id: uuid.UUID | None = None
    description: str | None = None


@dataclass(frozen=True, slots=True)
class Posting:
    """What a document posts: its date, its lines, and what the entry says it is."""

    entry_date: date
    lines: Sequence[PostingLine]
    description: str
    # Null: the system.
    prepared_by: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class EntryRef:
    id: uuid.UUID
    number: str
    entry_date: date


def entry_ref(entry: JournalEntry) -> EntryRef:
    if entry.number is None:
        msg = "Only a posted entry has a number"
        raise ValueError(msg)
    return EntryRef(entry.id, entry.number, entry.entry_date)


class SourcePostings:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.entries = EntryRepository(session, organization_id)
        self.reads = PostingReads(session, organization_id)

    async def post(self, source: SourceRef, kind: PostingKind, posting: Posting) -> JournalEntry:
        posted = await self._posted(source, kind)
        if posted is not None:
            return posted
        journal = await self.reads.default_journal(kind.journal_type)
        if journal is None:
            detail = field_detail(
                "journal_id",
                FieldErrorCode.REQUIRED,
                {"type": kind.journal_type.value},
                message_key="errors.finance.no_default_journal",
            )
            raise finance_error(FinanceError.JOURNAL_MISSING, [detail])
        accounts = await self._accounts(posting.lines)
        entry = JournalEntry(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            journal_id=journal.id,
            entry_date=posting.entry_date,
            description=posting.description,
            posting_kind=kind.code,
            source_type=source.entity_type,
            source_id=source.id,
            prepared_by_id=posting.prepared_by,
            status=EntryStatus.DRAFT,
        )
        self.session.add(entry)
        rows = [
            JournalLine(
                organization_id=self.organization_id,
                journal_entry_id=entry.id,
                line_no=number,
                account_id=account_id,
                currency_code=line.currency,
                amount_currency=line.amount,
                cost_center_id=line.cost_center_id,
                analytic_account_id=line.analytic_account_id,
                finance_partner_id=line.finance_partner_id,
                description=line.description,
            )
            for number, (line, account_id) in enumerate(
                zip(posting.lines, accounts, strict=True), start=1
            )
        ]
        if error := missing_dimensions(kind, rows):
            raise error
        await self.session.flush()  # Before its lines, which refer to it.
        self.session.add_all(rows)
        service = PostingService(self.session, self.organization_id)
        return await service.post(entry, rows, posting.prepared_by)

    async def reverse(
        self,
        source: SourceRef,
        kind: PostingKind,
        reason: str,
        on: date | None,
        reversed_by: uuid.UUID | None,
    ) -> JournalEntry | None:
        """Undoes what the source has posted. None when it has nothing posted: also when asked
        again, since a corrected source can be posted anew in between."""
        posted = await self._posted(source, kind)
        if posted is None:
            return None
        service = ReversalService(self.session, self.organization_id)
        return await service.reverse(posted, reason, on, reversed_by)

    async def _posted(self, source: SourceRef, kind: PostingKind) -> JournalEntry | None:
        key = f"finance.posting:{self.organization_id}:{source.entity_type}:{kind.code}"
        await lock_for_transaction(self.session, key, source.id)
        return await self.entries.posted_for(source.entity_type, source.id, kind.code)

    async def _accounts(self, lines: Sequence[PostingLine]) -> list[uuid.UUID]:
        """The account of each line; a role is looked up in the organization's mapping."""
        roles = {line.account for line in lines if isinstance(line.account, AccountRole)}
        mapped = await self.reads.accounts_of(roles) if roles else {}
        unmapped = sorted(roles - mapped.keys())
        if unmapped:
            details = [
                field_detail(
                    role.value,
                    FieldErrorCode.REQUIRED,
                    {"role": role.value},
                    message_key="errors.finance.role_without_account",
                )
                for role in unmapped
            ]
            raise finance_error(FinanceError.ACCOUNT_ROLE_UNMAPPED, details)
        return [
            mapped[line.account] if isinstance(line.account, AccountRole) else line.account
            for line in lines
        ]
