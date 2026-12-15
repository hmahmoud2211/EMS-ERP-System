"""Posting and reversing entries by hand (ACCOUNTING_RULES §3, §4; D-095), with SoD-02."""

import uuid
from decimal import Decimal

from app.core.exceptions import AppError, ErrorCode
from app.modules.finance.enums import EntryStatus
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import JournalEntry
from app.modules.finance.repositories.entries import EntryRepository, PostingReads
from app.modules.finance.schemas.entries import JournalEntryReverse
from app.modules.finance.services.common import FinanceService
from app.modules.finance.services.posting import PostingService
from app.modules.finance.services.reversal import ReversalService
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class LedgerService(FinanceService):
    async def post(self, entry_id: uuid.UUID, version: int) -> JournalEntry:
        entries = EntryRepository(self.session, self.organization_id)
        entry = found(await entries.get(entry_id, lock=True))
        ensure_version(entry.version, version)
        if entry.status != EntryStatus.DRAFT:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        settings = await PostingReads(self.session, self.organization_id).settings()
        threshold = settings.dual_control_threshold if settings else None

        def allow(total: Decimal) -> None:
            """Two people for an entry above the threshold, and for every one without any."""
            if entry.prepared_by_id == self.user_id and (threshold is None or total > threshold):
                raise finance_error(FinanceError.DUAL_CONTROL)

        posting = PostingService(self.session, self.organization_id)
        await posting.post(entry, await entries.lines(entry_id), self.user_id, allow)
        await self.session.commit()
        return found(await entries.get(entry_id))

    async def reverse(self, entry_id: uuid.UUID, payload: JournalEntryReverse) -> JournalEntry:
        """Returns the reversal. An entry that another module posted is corrected there: reversed
        here, its document would still say it is posted."""
        entries = EntryRepository(self.session, self.organization_id)
        entry = found(await entries.get(entry_id, lock=True))
        ensure_version(entry.version, payload.version)
        if entry.status == EntryStatus.REVERSED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        if entry.source_id is not None:
            raise finance_error(FinanceError.HAS_SOURCE)
        service = ReversalService(self.session, self.organization_id)
        reversal = await service.reverse(entry, payload.reason, payload.reversal_date, self.user_id)
        await self.session.commit()
        return found(await entries.get(reversal.id))
