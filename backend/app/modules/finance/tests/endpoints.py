"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. The preparer, who calls every endpoint, prepared the draft; the
organization's dual-control amount lets them post it. The account, the journal, and the year are not
in use, so each can be changed and deleted.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from app.modules.finance import permissions
from app.modules.finance.enums import AccountType
from app.modules.finance.tests.support import (
    ACCOUNTS,
    API,
    DAY,
    ENTRIES,
    JOURNALS,
    PERIODS,
    RATES,
    ROLES,
    SETTINGS,
    YEAR,
    YEARS,
    Books,
    open_ledger,
)
from app.shared.services.postings import JournalType
from tests.support.api import Endpoint


@dataclass(frozen=True)
class FinanceRecords:
    preparer_id: uuid.UUID
    account_id: uuid.UUID
    inactive_account_id: uuid.UUID
    journal_id: uuid.UUID
    inactive_journal_id: uuid.UUID
    fiscal_year_id: uuid.UUID
    period_id: uuid.UUID
    locked_period_id: uuid.UUID
    rate_id: uuid.UUID
    draft_id: uuid.UUID
    entry_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> FinanceRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return FinanceRecords(*(uuid.uuid7() for _ in range(11)))


async def finance_records(books: Books) -> FinanceRecords:
    ledger = await open_ledger(books)
    preparer_id = await books.user()
    await books.threshold("1000")
    await books.lock(DAY.replace(month=1))
    await books.role("bank", ledger.bank_id)
    return FinanceRecords(
        preparer_id=preparer_id,
        account_id=await books.account(),
        inactive_account_id=await books.account(status="inactive"),
        journal_id=await books.journal(is_default=False),
        inactive_journal_id=await books.journal(is_default=False, status="inactive"),
        fiscal_year_id=await books.year(YEAR + 1),
        period_id=await books.period_id(),
        locked_period_id=await books.period_id(DAY.replace(month=1)),
        rate_id=await books.rate("USD", "50.5"),
        draft_id=await books.draft(ledger.journal_id, ledger.sale(), prepared_by=preparer_id),
        entry_id=await books.posted(ledger.journal_id, ledger.sale()),
    )


type FinanceEndpoint = Endpoint[FinanceRecords]
type Body = Callable[[FinanceRecords], dict[str, Any]]


def _body(**values: Any) -> Body:
    return lambda _: values


_VERSION = _body(version=1)
_LOCKED = _body(version=2)  # Locking it was its first change.
# A role is named by its code. The organization's other roles have no account.
BANK_ROLE: Final = f"{ROLES}/bank"


def _entry(records: FinanceRecords) -> dict[str, Any]:
    account = {"account_id": str(records.account_id), "currency_code": "EGP"}
    return {
        "journal_id": str(records.journal_id),
        "entry_date": DAY.isoformat(),
        "description": "Synthetic entry",
        "lines": [account | {"debit": "10.00"}, account | {"credit": "10.00"}],
    }


ENDPOINTS: Final[tuple[FinanceEndpoint, ...]] = (
    Endpoint("GET", ACCOUNTS, permissions.ACCOUNTS_VIEW, "account"),
    Endpoint("GET", f"{ACCOUNTS}/{{id}}", permissions.ACCOUNTS_VIEW, "account"),
    Endpoint(
        "POST",
        ACCOUNTS,
        permissions.ACCOUNTS_MANAGE,
        "account",
        _body(code="1000", name_en="Synthetic", account_type=AccountType.ASSET, subtype="cash"),
    ),
    Endpoint(
        "PATCH",
        f"{ACCOUNTS}/{{id}}",
        permissions.ACCOUNTS_MANAGE,
        "account",
        _body(version=1, name_en="Renamed"),
    ),
    Endpoint(
        "POST",
        f"{ACCOUNTS}/{{id}}/actions/activate",
        permissions.ACCOUNTS_MANAGE,
        "inactive_account",
        _VERSION,
    ),
    Endpoint(
        "POST",
        f"{ACCOUNTS}/{{id}}/actions/deactivate",
        permissions.ACCOUNTS_MANAGE,
        "account",
        _VERSION,
    ),
    Endpoint("DELETE", f"{ACCOUNTS}/{{id}}", permissions.ACCOUNTS_MANAGE, "account"),
    Endpoint("GET", ROLES, permissions.ACCOUNTS_VIEW, "account"),
    Endpoint(
        "PUT",
        BANK_ROLE,
        permissions.ACCOUNTS_MANAGE,
        "account",
        lambda records: {"account_id": str(records.account_id)},
    ),
    Endpoint("DELETE", BANK_ROLE, permissions.ACCOUNTS_MANAGE, "account"),
    Endpoint("GET", JOURNALS, permissions.VIEW, "journal"),
    Endpoint("GET", f"{JOURNALS}/{{id}}", permissions.VIEW, "journal"),
    Endpoint(
        "POST",
        JOURNALS,
        permissions.ACCOUNTS_MANAGE,
        "journal",
        _body(code="BNK", name_en="Synthetic", journal_type=JournalType.BANK),
    ),
    Endpoint(
        "PATCH",
        f"{JOURNALS}/{{id}}",
        permissions.ACCOUNTS_MANAGE,
        "journal",
        _body(version=1, name_en="Renamed"),
    ),
    Endpoint(
        "POST",
        f"{JOURNALS}/{{id}}/actions/make-default",
        permissions.ACCOUNTS_MANAGE,
        "journal",
        _VERSION,
    ),
    Endpoint(
        "POST",
        f"{JOURNALS}/{{id}}/actions/activate",
        permissions.ACCOUNTS_MANAGE,
        "inactive_journal",
        _VERSION,
    ),
    Endpoint(
        "POST",
        f"{JOURNALS}/{{id}}/actions/deactivate",
        permissions.ACCOUNTS_MANAGE,
        "journal",
        _VERSION,
    ),
    Endpoint("DELETE", f"{JOURNALS}/{{id}}", permissions.ACCOUNTS_MANAGE, "journal"),
    Endpoint("GET", YEARS, permissions.VIEW, "fiscal_year"),
    Endpoint("GET", f"{YEARS}/{{id}}", permissions.VIEW, "fiscal_year"),
    Endpoint(
        "POST", YEARS, permissions.FISCAL_YEARS_MANAGE, "fiscal_year", _body(start_year=YEAR + 2)
    ),
    Endpoint("DELETE", f"{YEARS}/{{id}}", permissions.FISCAL_YEARS_MANAGE, "fiscal_year"),
    Endpoint(
        "POST", f"{PERIODS}/{{id}}/actions/lock", permissions.PERIODS_LOCK, "period", _VERSION
    ),
    Endpoint(
        "POST",
        f"{PERIODS}/{{id}}/actions/unlock",
        permissions.PERIODS_LOCK,
        "locked_period",
        _LOCKED,
    ),
    Endpoint("GET", RATES, permissions.VIEW, "rate"),
    Endpoint("GET", f"{RATES}/{{id}}", permissions.VIEW, "rate"),
    Endpoint(
        "POST",
        RATES,
        permissions.EXCHANGE_RATES_MANAGE,
        "rate",
        _body(currency_code="EUR", rate_date=DAY.isoformat(), rate="55.1"),
    ),
    Endpoint(
        "PATCH",
        f"{RATES}/{{id}}",
        permissions.EXCHANGE_RATES_MANAGE,
        "rate",
        _body(version=1, rate="51"),
    ),
    Endpoint("DELETE", f"{RATES}/{{id}}", permissions.EXCHANGE_RATES_MANAGE, "rate"),
    Endpoint("GET", ENTRIES, permissions.ENTRIES_VIEW, "entry"),
    Endpoint("GET", f"{ENTRIES}/{{id}}", permissions.ENTRIES_VIEW, "entry"),
    Endpoint("POST", ENTRIES, permissions.ENTRIES_CREATE, "entry", _entry),
    Endpoint(
        "PATCH",
        f"{ENTRIES}/{{id}}",
        permissions.ENTRIES_CREATE,
        "draft",
        _body(version=1, description="Changed"),
    ),
    Endpoint("DELETE", f"{ENTRIES}/{{id}}", permissions.ENTRIES_CREATE, "draft"),
    Endpoint("POST", f"{ENTRIES}/{{id}}/actions/post", permissions.ENTRIES_POST, "draft", _VERSION),
    Endpoint(
        "POST",
        f"{ENTRIES}/{{id}}/actions/reverse",
        permissions.ENTRIES_REVERSE,
        "entry",
        _body(version=2, reason="Entered twice"),
    ),
    Endpoint("GET", f"{API}/analytic-accounts", permissions.ANALYTIC_ACCOUNTS_VIEW, ""),
    Endpoint("GET", f"{API}/finance-partners", permissions.VIEW, ""),
    Endpoint("GET", SETTINGS, permissions.VIEW, ""),
    Endpoint("PUT", SETTINGS, permissions.SETTINGS_MANAGE, "", _body(dual_control_threshold="5")),
)
