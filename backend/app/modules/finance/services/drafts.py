"""Manual journal entries while they are drafts (ACCOUNTING_RULES §3, D-095).

Only whoever prepared a draft changes it. Otherwise one person could put their own figures into a
colleague's draft and post them, which is what SoD-02 keeps apart. Anyone who may create entries
may throw a draft away.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.enums import EntryStatus
from app.modules.finance.models import Journal, JournalEntry, JournalLine
from app.modules.finance.postings import MANUAL
from app.modules.finance.repositories.entries import EntryRepository
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.entries import (
    JournalEntryCreate,
    JournalEntryUpdate,
    JournalLineWrite,
)
from app.modules.finance.services.common import FinanceService, changes_any, invalid, problem
from app.modules.finance.services.line_checks import LineChecks
from app.shared.services.audit.events import record_event
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import ReferenceCheck, apply, found
from app.shared.services.versioning import ensure_version


class DraftService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.entries = EntryRepository(session, self.organization_id)

    async def page(self, query: ListQuery) -> Page[JournalEntry]:
        return await self.entries.page(query)

    async def get(self, entry_id: uuid.UUID) -> JournalEntry:
        return found(await self.entries.get(entry_id))

    async def create(self, payload: JournalEntryCreate) -> JournalEntry:
        await self._check_journal(payload.journal_id)
        entry = JournalEntry(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            posting_kind=MANUAL.code,
            prepared_by_id=self.user_id,
            status=EntryStatus.DRAFT,
            **payload.model_dump(exclude={"lines"}),
        )
        rows = await self._checked_lines(entry.id, payload.lines)
        self.session.add(entry)
        await self.session.flush()  # Before its lines, which refer to it.
        self.session.add_all(rows)
        self._record_lines(entry, rows)
        return await self._committed(entry.id)

    async def update(self, entry_id: uuid.UUID, payload: JournalEntryUpdate) -> JournalEntry:
        entry = await self._draft(entry_id)
        if entry.prepared_by_id != self.user_id:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        ensure_version(entry.version, payload.version)
        changes = payload.model_dump(exclude_unset=True, exclude={"version", "lines"})
        if changes_any(entry, changes, ("journal_id",)):
            await self._check_journal(changes["journal_id"])
        if payload.lines is not None:
            rows = await self._checked_lines(entry.id, payload.lines)
            of_entry = JournalLine.journal_entry_id == entry.id
            mine = JournalLine.organization_id == self.organization_id
            await self.session.execute(delete(JournalLine).where(mine, of_entry))
            self.session.add_all(rows)
            self._record_lines(entry, rows)
        apply(entry, changes)
        # Its lines are child rows: touching the entry bumps its version as well.
        entry.updated_at = datetime.now(UTC)
        return await self._committed(entry.id)

    async def delete(self, entry_id: uuid.UUID) -> None:
        await self.session.delete(await self._draft(entry_id))
        await self.session.commit()

    async def _draft(self, entry_id: uuid.UUID) -> JournalEntry:
        entry = found(await self.entries.get(entry_id, lock=True))
        if entry.status != EntryStatus.DRAFT:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return entry

    async def _check_journal(self, journal_id: uuid.UUID) -> None:
        journals = RecordRepository(self.session, Journal, self.organization_id)
        references = ReferenceCheck()
        references.check("journal_id", await journals.get(journal_id))
        references.raise_if_any()

    async def _checked_lines(
        self, entry_id: uuid.UUID, lines: Sequence[JournalLineWrite]
    ) -> list[JournalLine]:
        _check_sides(lines)
        rows = [
            JournalLine(
                organization_id=self.organization_id,
                journal_entry_id=entry_id,
                line_no=number,
                amount_currency=line.debit if line.debit is not None else -(line.credit or 0),
                **line.model_dump(exclude={"debit", "credit"}),
            )
            for number, line in enumerate(lines, start=1)
        ]
        await LineChecks(self.session, self.organization_id).check(rows)
        return rows

    def _record_lines(self, entry: JournalEntry, rows: Sequence[JournalLine]) -> None:
        """What a draft said before someone changed it is part of the audit trail."""
        lines = [
            {
                "account_id": row.account_id,
                "amount": row.amount_currency,
                "currency": row.currency_code,
            }
            for row in rows
        ]
        record_event(
            self.session,
            "finance.journal_entry.lines_written",
            organization_id=self.organization_id,
            entity_type="finance.journal_entry",
            entity_id=entry.id,
            details={"lines": lines},
        )

    async def _committed(self, entry_id: uuid.UUID) -> JournalEntry:
        await self.session.commit()
        return await self.get(entry_id)


def _check_sides(lines: Sequence[JournalLineWrite]) -> None:
    """Each line is a debit or a credit (I-2)."""
    details = []
    for index, line in enumerate(lines):
        if line.debit is None and line.credit is None:
            details.append(field_detail(f"lines.{index}.debit", FieldErrorCode.REQUIRED))
        elif line.debit is not None and line.credit is not None:
            code = FieldErrorCode.INVALID_CHOICE
            details.append(problem(f"lines.{index}.credit", code, "one_side"))
    invalid(*details)
