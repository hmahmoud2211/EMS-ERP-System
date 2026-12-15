"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from collections.abc import Sequence
from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class FinanceError(StrEnum):
    # Chart of accounts
    HIERARCHY_CYCLE = "finance.hierarchy_cycle"
    PARENT_INACTIVE = "finance.parent_inactive"
    # Active accounts are under it, or a role stands for it.
    ACTIVE_DEPENDENTS = "finance.active_dependents"
    # Its type, currency, and place among the postable ones are fixed: it has lines.
    ACCOUNT_IN_USE = "finance.account_in_use"
    # Journals
    DEFAULT_JOURNAL = "finance.default_journal"
    JOURNAL_CODE_FIXED = "finance.journal_code_fixed"
    # Fiscal years
    FISCAL_YEAR_OVERLAPS = "finance.fiscal_year_overlaps"
    NO_PERIOD = "finance.no_period"
    # Posting
    UNBALANCED_ENTRY = "finance.unbalanced_entry"
    EXCHANGE_RATE_MISSING = "finance.exchange_rate_missing"
    ACCOUNT_ROLE_UNMAPPED = "finance.account_role_unmapped"
    JOURNAL_MISSING = "finance.journal_missing"
    DIMENSION_MISSING = "finance.dimension_missing"
    # SoD-02: whoever prepared it may not post it.
    DUAL_CONTROL = "finance.dual_control"
    # Reversal
    IS_A_REVERSAL = "finance.is_a_reversal"
    # Another module's document made it: correct the document.
    HAS_SOURCE = "finance.has_source"


_STATUS: dict[FinanceError, int] = dict.fromkeys(FinanceError, 409) | {
    FinanceError.HIERARCHY_CYCLE: 422,
    FinanceError.UNBALANCED_ENTRY: 422,
    FinanceError.DIMENSION_MISSING: 422,
    FinanceError.DUAL_CONTROL: 403,
}


def finance_error(code: FinanceError, details: Sequence[ErrorDetail] = ()) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=list(details))
