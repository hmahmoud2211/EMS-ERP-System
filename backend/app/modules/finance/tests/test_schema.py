"""Database rules of the finance tables (DATABASE_SCHEMA §14)."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.finance.models import (
    Account,
    AccountingPeriod,
    AccountRoleMapping,
    AnalyticAccount,
    ExchangeRate,
    FinancePartner,
    FinanceSettings,
    FiscalYear,
    Journal,
    JournalEntry,
    JournalLine,
)
from app.modules.finance.tests.support import DAY, Books, Ledger
from tests.support.constraints import insert, violated_constraint

_VALID: dict[type[Any], dict[str, Any]] = {
    Account: {
        "code": "9",
        "path": "/x/",
        "name_en": "Synthetic",
        "account_type": "asset",
        "subtype": "bank",
        "is_postable": True,
    },
    Journal: {"code": "J", "name_en": "Synthetic", "journal_type": "general"},
    FiscalYear: {"name": "X", "start_date": date(2030, 1, 1), "end_date": date(2030, 12, 31)},
    ExchangeRate: {"currency_code": "USD", "rate_date": DAY, "rate": Decimal(50)},
    FinanceSettings: {},
    AnalyticAccount: {
        "code": "P",
        "name_en": "Synthetic",
        "source_type": "projects.project",
        "source_id": uuid.uuid7(),
    },
    FinancePartner: {
        "partner_kind": "customer",
        "name_en": "Synthetic",
        "source_type": "crm.customer",
        "source_id": uuid.uuid7(),
    },
    JournalEntry: {"entry_date": DAY, "description": "Synthetic", "posting_kind": "manual"},
    JournalLine: {"line_no": 1, "currency_code": "EGP", "amount_currency": Decimal(1)},
}


def _record(books: Books, model: type[Any], **overrides: Any) -> Any:
    values = _VALID[model] | overrides
    return model(id=uuid.uuid7(), organization_id=books.organization_id, **values)


@pytest.mark.parametrize(
    ("model", "overrides", "constraint"),
    [
        (Account, {"account_type": "other"}, "ck_accounts_account_type"),
        (Account, {"status": "lost"}, "ck_accounts_status"),
        (Account, {"name_en": None}, "ck_accounts_name_present"),
        (Account, {"subtype": None}, "ck_accounts_postable_has_subtype"),
        (Account, {"subtype": "payable"}, "ck_accounts_subtype_fits_type"),
        (Account, {"currency_code": "XXX"}, "fk_accounts_currency_code_currencies"),
        (Journal, {"journal_type": "secret"}, "ck_journals_journal_type"),
        (Journal, {"name_en": None}, "ck_journals_name_present"),
        (Journal, {"is_default": True, "status": "inactive"}, "ck_journals_default_is_active"),
        (FiscalYear, {"end_date": date(2030, 1, 1)}, "ck_fiscal_years_dates_in_order"),
        (ExchangeRate, {"rate": Decimal(0)}, "ck_exchange_rates_rate_positive"),
        (
            FinanceSettings,
            {"dual_control_threshold": Decimal(-1)},
            "ck_finance_settings_threshold_not_negative",
        ),
        (AnalyticAccount, {"source_type": "project"}, "ck_analytic_accounts_source_type_format"),
        (AnalyticAccount, {"name_en": None}, "ck_analytic_accounts_name_present"),
        (FinancePartner, {"partner_kind": "friend"}, "ck_finance_partners_partner_kind"),
        (FinancePartner, {"status": "lost"}, "ck_finance_partners_status"),
    ],
)
async def test_what_a_record_may_say(
    books: Books, model: type[Any], overrides: dict[str, Any], constraint: str
) -> None:
    record = _record(books, model, **overrides)
    assert await violated_constraint(books.session, record) == constraint


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"source_type": "crm.deal"}, "ck_journal_entries_source_complete"),
        ({"source_id": uuid.uuid7()}, "ck_journal_entries_source_complete"),
        (
            {"source_type": "deal", "source_id": uuid.uuid7()},
            "ck_journal_entries_source_type_format",
        ),
        ({"number": "GEN-1"}, "ck_journal_entries_posted_is_complete"),
        ({"posted_at": datetime.now(UTC)}, "ck_journal_entries_posted_is_complete"),
        ({"total": Decimal(1)}, "ck_journal_entries_posted_is_complete"),
    ],
)
async def test_what_a_draft_may_say(
    ledger: Ledger, overrides: dict[str, Any], constraint: str
) -> None:
    record = _record(ledger.books, JournalEntry, journal_id=ledger.journal_id, **overrides)
    assert await violated_constraint(ledger.books.session, record) == constraint


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"amount_currency": Decimal(0)}, "ck_journal_lines_amount_not_zero"),
        ({"debit": Decimal(1)}, "ck_journal_lines_one_side"),
        ({"exchange_rate": Decimal(1)}, "ck_journal_lines_one_side"),
        ({"debit": 1, "credit": 1, "exchange_rate": 1}, "ck_journal_lines_one_side"),
        ({"debit": 0, "credit": 1, "exchange_rate": 1}, "ck_journal_lines_one_side"),
        ({"debit": -1, "credit": 0, "exchange_rate": 1}, "ck_journal_lines_one_side"),
        (
            {"amount_currency": -1, "debit": 1, "credit": 0, "exchange_rate": 1},
            "ck_journal_lines_one_side",
        ),
        ({"debit": 1, "credit": 0, "exchange_rate": 0}, "ck_journal_lines_rate_positive"),
        ({"currency_code": "XXX"}, "fk_journal_lines_currency_code_currencies"),
    ],
)
async def test_what_a_line_may_say(
    ledger: Ledger, overrides: dict[str, Any], constraint: str
) -> None:
    """I-2: one side, and never a negative one."""
    entry_id = await ledger.books.draft(ledger.journal_id, [])
    keys = {"journal_entry_id": entry_id, "account_id": ledger.bank_id}
    record = _record(ledger.books, JournalLine, **keys | overrides)
    assert await violated_constraint(ledger.books.session, record) == constraint


async def test_an_amount_may_convert_to_nothing(ledger: Ledger) -> None:
    """A hundredth of a small currency rounds away. The line still says which side it is on."""
    entry_id = await ledger.books.draft(ledger.journal_id, [])
    record = _record(
        ledger.books,
        JournalLine,
        journal_entry_id=entry_id,
        account_id=ledger.bank_id,
        debit=0,
        credit=0,
        exchange_rate=Decimal("0.001"),
    )
    await insert(ledger.books.session, record)


async def test_what_there_is_one_of(ledger: Ledger, elsewhere: Books) -> None:
    books = ledger.books
    source = {"source_type": "crm.deal", "source_id": uuid.uuid7()}
    await books.account(code="9")
    await books.role("bank", ledger.bank_id)
    await books.rate("USD", "50")
    await books.threshold(None)
    entry_id = await books.posted(ledger.journal_id, ledger.sale())
    draft_id = await books.draft(ledger.journal_id, ledger.sale(), reversal_of_id=entry_id)
    line = {"journal_entry_id": draft_id, "account_id": ledger.bank_id}
    await insert(books.session, _record(books, AnalyticAccount, **source))
    cases = {
        "uq_accounts_organization_id_code": _record(books, Account),
        "uq_account_roles_organization_id_role": AccountRoleMapping(
            organization_id=books.organization_id, role="bank", account_id=ledger.expense_id
        ),
        "uq_journals_organization_id_code": _record(books, Journal, code="GEN"),
        "uq_journals_default": _record(books, Journal, is_default=True),
        "uq_fiscal_years_organization_id_name": _record(books, FiscalYear, name="FY2027"),
        "uq_exchange_rates_organization_id_currency_code_rate_date": _record(books, ExchangeRate),
        "uq_finance_settings_organization_id": _record(books, FinanceSettings),
        "uq_analytic_accounts_organization_id_source_type_source_id": _record(
            books, AnalyticAccount, **source
        ),
        "uq_journal_entries_reversal_of": _record(
            books, JournalEntry, journal_id=ledger.journal_id, reversal_of_id=entry_id
        ),
        "uq_journal_lines_organization_id_journal_entry_id_line_no": _record(
            books, JournalLine, **line
        ),
    }
    for constraint, record in cases.items():
        assert await violated_constraint(books.session, record) == constraint
    # Each organization has its own.
    await elsewhere.account(code="9")
    await elsewhere.journal(code="GEN")
    await elsewhere.year()
    await elsewhere.rate("USD", "50")


async def test_days_belong_to_one_year_and_one_period(ledger: Ledger, elsewhere: Books) -> None:
    books = ledger.books
    overlapping = {"start_date": date(2027, 12, 31), "end_date": date(2028, 12, 30)}
    year = _record(books, FiscalYear, **overlapping)
    assert await violated_constraint(books.session, year) == "ex_fiscal_years_no_overlap"
    await insert(elsewhere.session, _record(elsewhere, FiscalYear, **overlapping))

    later = await books.year(2028)
    period = {"organization_id": books.organization_id, "fiscal_year_id": later}
    cases = {
        "ex_accounting_periods_no_overlap": (12, date(2028, 12, 31), date(2029, 1, 31)),
        "ck_accounting_periods_period_no_range": (13, date(2029, 2, 1), date(2029, 2, 28)),
        "uq_accounting_periods_fiscal_year_id_period_no": (
            12,
            date(2029, 2, 1),
            date(2029, 2, 28),
        ),
    }
    for constraint, (number, start_date, end_date) in cases.items():
        record = AccountingPeriod(
            id=uuid.uuid7(), period_no=number, start_date=start_date, end_date=end_date, **period
        )
        assert await violated_constraint(books.session, record) == constraint


async def test_a_locked_period_says_since_when(ledger: Ledger) -> None:
    period = await ledger.books.session.get_one(AccountingPeriod, await ledger.books.period_id())
    period.status = "locked"
    with pytest.raises(IntegrityError, match="ck_accounting_periods_lock_recorded"):
        await ledger.books.session.flush()


async def test_everything_belongs_to_one_organization(ledger: Ledger, elsewhere: Books) -> None:
    books = ledger.books
    entry_id = await books.draft(ledger.journal_id, [])
    line = {"journal_entry_id": entry_id, "account_id": ledger.bank_id}
    their_journal = await elsewhere.journal()
    their_year = _record(elsewhere, FiscalYear)
    await insert(elsewhere.session, their_year)
    records = [
        _record(books, Account, parent_id=await elsewhere.account(is_postable=False)),
        AccountRoleMapping(
            organization_id=books.organization_id, role="bank", account_id=await elsewhere.account()
        ),
        AccountingPeriod(
            id=uuid.uuid7(),
            organization_id=books.organization_id,
            fiscal_year_id=their_year.id,
            period_no=1,
            start_date=date(2040, 1, 1),
            end_date=date(2040, 1, 31),
        ),
        _record(books, JournalEntry, journal_id=their_journal),
        _record(
            books,
            JournalEntry,
            journal_id=ledger.journal_id,
            reversal_of_id=await elsewhere.draft(their_journal, []),
        ),
        _record(books, JournalLine, **line | {"account_id": await elsewhere.account()}),
        _record(books, JournalLine, cost_center_id=elsewhere.records.cost_center_id, **line),
        _record(books, JournalLine, analytic_account_id=await elsewhere.analytic_account(), **line),
        _record(books, JournalLine, finance_partner_id=await elsewhere.partner(), **line),
    ]
    for record in records:
        violated = await violated_constraint(books.session, record)
        assert violated.startswith(f"fk_{record.__tablename__}_organization_id_"), violated
