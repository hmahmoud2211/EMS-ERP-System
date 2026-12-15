"""List-endpoint specifications of the finance module (API_CONVENTIONS §6)."""

from app.modules.finance.enums import AccountSubtype, AccountType, EntryStatus, PartnerKind
from app.modules.finance.models import (
    Account,
    AnalyticAccount,
    ExchangeRate,
    FinancePartner,
    FiscalYear,
    Journal,
    JournalEntry,
)
from app.modules.organizations.interface import RecordStatus
from app.shared.services.postings import JournalType
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STATUSES = tuple(RecordStatus)
_STRING, _CHOICE, _UUID, _DATE = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATE,
)

ACCOUNT_SPEC = QuerySpec(
    tiebreaker=Account.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Account.status, _CHOICE, choices=_STATUSES),
        FilterField("account_type", Account.account_type, _CHOICE, choices=tuple(AccountType)),
        FilterField(
            "subtype", Account.subtype, _CHOICE, choices=tuple(AccountSubtype), nullable=True
        ),
        FilterField("is_postable", Account.is_postable, FieldType.BOOLEAN),
        FilterField("parent_id", Account.parent_id, _UUID, nullable=True),
        FilterField("currency_code", Account.currency_code, _STRING, nullable=True),
    ),
    sorts=(SortField("code", Account.code, _STRING),),
    search_columns=(Account.code, Account.name_en, Account.name_ar),
    allow_total=True,
)

JOURNAL_SPEC = QuerySpec(
    tiebreaker=Journal.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Journal.status, _CHOICE, choices=_STATUSES),
        FilterField("journal_type", Journal.journal_type, _CHOICE, choices=tuple(JournalType)),
        FilterField("is_default", Journal.is_default, FieldType.BOOLEAN),
    ),
    sorts=(SortField("code", Journal.code, _STRING),),
    search_columns=(Journal.code, Journal.name_en, Journal.name_ar),
)

FISCAL_YEAR_SPEC = QuerySpec(
    tiebreaker=FiscalYear.id,
    default_sort=("-start_date",),
    # The year that a date is in: `start_date__lte=<it>&end_date__gte=<it>`.
    filters=(
        FilterField("start_date", FiscalYear.start_date, _DATE),
        FilterField("end_date", FiscalYear.end_date, _DATE),
    ),
    sorts=(SortField("start_date", FiscalYear.start_date, _DATE),),
)

EXCHANGE_RATE_SPEC = QuerySpec(
    tiebreaker=ExchangeRate.id,
    default_sort=("-rate_date", "currency_code"),
    filters=(
        FilterField("currency_code", ExchangeRate.currency_code, _STRING),
        FilterField("rate_date", ExchangeRate.rate_date, _DATE),
    ),
    sorts=(
        SortField("rate_date", ExchangeRate.rate_date, _DATE),
        SortField("currency_code", ExchangeRate.currency_code, _STRING),
    ),
)

ENTRY_SPEC = QuerySpec(
    tiebreaker=JournalEntry.id,
    default_sort=("-entry_date", "-created_at"),
    filters=(
        FilterField("status", JournalEntry.status, _CHOICE, choices=tuple(EntryStatus)),
        FilterField("journal_id", JournalEntry.journal_id, _UUID),
        FilterField("entry_date", JournalEntry.entry_date, _DATE),
        FilterField("posting_kind", JournalEntry.posting_kind, _STRING),
        FilterField("source_type", JournalEntry.source_type, _STRING, nullable=True),
        FilterField("source_id", JournalEntry.source_id, _UUID, nullable=True),
        FilterField("prepared_by_id", JournalEntry.prepared_by_id, _UUID, nullable=True),
    ),
    sorts=(
        SortField("entry_date", JournalEntry.entry_date, _DATE),
        SortField("number", JournalEntry.number, _STRING, nullable=True),
        SortField("created_at", JournalEntry.created_at, FieldType.DATETIME),
    ),
    search_columns=(JournalEntry.number, JournalEntry.description),
)

ANALYTIC_ACCOUNT_SPEC = QuerySpec(
    tiebreaker=AnalyticAccount.id,
    default_sort=("code",),
    filters=(
        FilterField("status", AnalyticAccount.status, _CHOICE, choices=_STATUSES),
        FilterField("source_type", AnalyticAccount.source_type, _STRING),
        FilterField("source_id", AnalyticAccount.source_id, _UUID),
    ),
    sorts=(SortField("code", AnalyticAccount.code, _STRING),),
    search_columns=(AnalyticAccount.code, AnalyticAccount.name_en, AnalyticAccount.name_ar),
)

FINANCE_PARTNER_SPEC = QuerySpec(
    tiebreaker=FinancePartner.id,
    default_sort=("name_en", "name_ar"),
    filters=(
        FilterField("status", FinancePartner.status, _CHOICE, choices=_STATUSES),
        FilterField(
            "partner_kind", FinancePartner.partner_kind, _CHOICE, choices=tuple(PartnerKind)
        ),
        FilterField("source_type", FinancePartner.source_type, _STRING),
        FilterField("source_id", FinancePartner.source_id, _UUID),
    ),
    sorts=(
        SortField("name_en", FinancePartner.name_en, _STRING, nullable=True),
        SortField("name_ar", FinancePartner.name_ar, _STRING, nullable=True),
    ),
    search_columns=(FinancePartner.name_en, FinancePartner.name_ar),
)
