"""Journals (D-095): the books entries are numbered in, and each type's default one."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import Journal, JournalEntry
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.journals import JournalCreate, JournalUpdate
from app.modules.finance.services.common import NAMES, FinanceService, changes_any
from app.modules.organizations.interface import RecordStatus
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, change_status, ensure_named, found, merged
from app.shared.services.versioning import ensure_version

_CONSTRAINTS: Final = {"uq_journals_organization_id_code": "code"}


class JournalService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.journals = RecordRepository(session, Journal, self.organization_id)
        self.entries = RecordRepository(session, JournalEntry, self.organization_id)

    async def page(self, query: ListQuery) -> Page[Journal]:
        return await self.journals.page(query)

    async def get(self, journal_id: uuid.UUID) -> Journal:
        return found(await self.journals.get(journal_id))

    async def create(self, payload: JournalCreate) -> Journal:
        await self.one_at_a_time("journals")
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        journal = Journal(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            is_default=await self._default(payload.journal_type) is None,
            **values,
        )
        async with guarded_write(self.session, _CONSTRAINTS):
            self.session.add(journal)
        return await self._committed(journal)

    async def update(self, journal_id: uuid.UUID, payload: JournalUpdate) -> Journal:
        journal = await self._to_change(journal_id, payload.version)
        changes = payload.changes()
        ensure_named(merged(journal, changes, *NAMES), *NAMES)
        numbered = JournalEntry.journal_id == journal_id, JournalEntry.number.is_not(None)
        if changes_any(journal, changes, ("code",)) and await self.entries.any(*numbered):
            raise finance_error(FinanceError.JOURNAL_CODE_FIXED)
        async with guarded_write(self.session, _CONSTRAINTS):
            apply(journal, changes)
        return await self._committed(journal)

    async def make_default(self, journal_id: uuid.UUID, version: int) -> Journal:
        """In place of its type's current default."""
        journal = await self._to_change(journal_id, version)
        if journal.is_default or journal.status != RecordStatus.ACTIVE:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        former = await self._default(journal.journal_type)
        if former is not None:
            former.is_default = False
            await self.session.flush()  # There is one at a time, also between two statements.
        journal.is_default = True
        return await self._committed(journal)

    async def activate(self, journal_id: uuid.UUID, version: int) -> Journal:
        journal = await self._to_change(journal_id, version)
        change_status(journal, RecordStatus.ACTIVE, version)
        return await self._committed(journal)

    async def deactivate(self, journal_id: uuid.UUID, version: int) -> Journal:
        """Never a default one: postings of its type would have nowhere to go."""
        journal = await self._to_change(journal_id, version)
        blocker = finance_error(FinanceError.DEFAULT_JOURNAL) if journal.is_default else None
        change_status(journal, RecordStatus.INACTIVE, version, blocker)
        return await self._committed(journal)

    async def delete(self, journal_id: uuid.UUID) -> None:
        await self.one_at_a_time("journals")
        journal = found(await self.journals.get(journal_id, lock=True))
        if journal.is_default:
            raise finance_error(FinanceError.DEFAULT_JOURNAL)
        await delete_unreferenced(self.session, journal)
        await self.session.commit()

    async def _default(self, journal_type: str) -> Journal | None:
        return await self.journals.one(Journal.journal_type == journal_type, Journal.is_default)

    async def _to_change(self, journal_id: uuid.UUID, version: int) -> Journal:
        """Locked: an entry that is being numbered in it finishes first."""
        await self.one_at_a_time("journals")
        journal = found(await self.journals.get(journal_id, lock=True))
        ensure_version(journal.version, version)
        return journal

    async def _committed(self, journal: Journal) -> Journal:
        await self.session.commit()
        await self.session.refresh(journal)
        return journal
