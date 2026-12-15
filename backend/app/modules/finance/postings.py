"""The posting kinds of the module itself (ACCOUNTING_RULES §5, D-095)."""

from typing import Final

from app.shared.services.postings import JournalType, PostingKind

MANUAL: Final = PostingKind("manual", "finance", JournalType.GENERAL)
# Goes to the journal of the entry it undoes, whatever its type.
REVERSAL: Final = PostingKind("reversal", "finance", JournalType.GENERAL)
KINDS: Final = (MANUAL, REVERSAL)
