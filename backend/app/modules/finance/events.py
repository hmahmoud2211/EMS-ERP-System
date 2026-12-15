"""The module's outbox events (D-087, ACCOUNTING_RULES §3). Ids only, never amounts."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class EntryPosted(BaseModel):
    entry_id: uuid.UUID
    posting_kind: str
    # The other module's document, if one made it.
    source_type: str | None
    source_id: uuid.UUID | None


class EntryReversed(BaseModel):
    entry_id: uuid.UUID
    reversal_id: uuid.UUID
    source_type: str | None
    source_id: uuid.UUID | None


ENTRY_POSTED: Final = EventType("finance.journal_entry.posted", EntryPosted)
ENTRY_REVERSED: Final = EventType("finance.journal_entry.reversed", EntryReversed)
EVENT_TYPES: Final = (ENTRY_POSTED, ENTRY_REVERSED)
