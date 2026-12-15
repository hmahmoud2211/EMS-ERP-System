"""Schemas for journal entries (D-095). Every amount is a decimal string (ACCOUNTING_RULES I-3)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.finance.enums import EntryStatus, PartnerKind
from app.modules.finance.models.entries import (
    DESCRIPTION_MAX_LENGTH,
    LINE_DESCRIPTION_MAX_LENGTH,
)
from app.modules.finance.schemas.accounts import AccountSummary
from app.modules.finance.schemas.journals import JournalSummary
from app.modules.organizations.interface import CostCenterSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode
from app.shared.schemas.money import DecimalText, PlainDecimal

MAX_LINES: Final = 200

type Amount = Annotated[DecimalText, Field(gt=0, max_digits=19, decimal_places=4)]
type EntryDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
type LineDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=LINE_DESCRIPTION_MAX_LENGTH),
]


class JournalLineWrite(RequestSchema):
    """Exactly one of `debit` and `credit`, in the line's own currency."""

    account_id: uuid.UUID
    debit: Amount | None = None
    credit: Amount | None = None
    currency_code: CurrencyCode
    cost_center_id: uuid.UUID | None = None
    analytic_account_id: uuid.UUID | None = None
    finance_partner_id: uuid.UUID | None = None
    description: LineDescription | None = None


type Lines = Annotated[list[JournalLineWrite], Field(min_length=1, max_length=MAX_LINES)]


class JournalEntryCreate(RequestSchema):
    """A draft. It may be unbalanced: posting it checks the balance, the period, and the rates."""

    journal_id: uuid.UUID
    entry_date: date
    description: EntryDescription
    lines: Lines


class JournalEntryUpdate(UpdateSchema):
    """`lines` replaces the draft's lines."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"journal_id", "entry_date", "description", "lines"}
    )

    journal_id: uuid.UUID | None = None
    entry_date: date | None = None
    description: EntryDescription | None = None
    lines: Lines | None = None


class JournalEntryReverse(ActionRequest):
    reason: EntryDescription = Field(description="It becomes the reversal's description")
    reversal_date: date | None = Field(
        default=None,
        description="Null: the entry's own date if its period is still open, otherwise today",
    )


class AnalyticAccountSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class FinancePartnerSummary(ResponseSchema):
    id: uuid.UUID
    partner_kind: PartnerKind
    name_en: str | None
    name_ar: str | None


class JournalEntrySummary(ResponseSchema):
    id: uuid.UUID
    number: str | None
    entry_date: date


class JournalLineRead(ResponseSchema):
    line_no: int
    account: AccountSummary
    # In `currency_code`; one of the two is null.
    debit: PlainDecimal | None
    credit: PlainDecimal | None
    currency_code: str
    # In the base currency, at `exchange_rate`. Null until the entry is posted.
    exchange_rate: PlainDecimal | None
    base_debit: PlainDecimal | None
    base_credit: PlainDecimal | None
    cost_center: CostCenterSummary | None
    analytic_account: AnalyticAccountSummary | None
    finance_partner: FinancePartnerSummary | None
    description: str | None


class CurrencyTotal(ResponseSchema):
    """What a currency's lines add up to."""

    currency_code: str
    debit: PlainDecimal
    credit: PlainDecimal


class JournalEntryListItem(ResponseSchema):
    id: uuid.UUID
    number: str | None = Field(description="Null until the entry is posted")
    journal: JournalSummary
    entry_date: date
    description: str
    status: EntryStatus
    posting_kind: str
    total: PlainDecimal | None = Field(
        description="Its debits in the base currency. Null until the entry is posted."
    )
    base_currency_code: str
    prepared_by: UserSummary | None
    version: int
    created_at: datetime
    updated_at: datetime


class JournalEntryRead(JournalEntryListItem):
    lines: list[JournalLineRead]
    totals: list[CurrencyTotal]
    source_type: str | None
    source_id: uuid.UUID | None
    posted_by: UserSummary | None
    posted_at: datetime | None
    reversal_of: JournalEntrySummary | None
    reversed_by: JournalEntrySummary | None
    can_update: bool = Field(description="A draft, which only whoever prepared it changes")
