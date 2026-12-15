"""The numbered document type of the module (D-088, D-095; ACCOUNTING_RULES I-10)."""

from typing import Final

from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

# Each journal counts on its own, from 1 every fiscal year: `GEN-2027-00001`.
JOURNAL_ENTRY: Final = DocumentType(
    "finance.journal_entry",
    NumberFormat("{SERIES}-{FY}-", 5, ResetPolicy.FISCAL_YEAR),
    gapless=True,
    by_series=True,
)
