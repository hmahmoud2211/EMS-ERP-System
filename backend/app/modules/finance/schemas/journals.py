"""Schemas for journals, fiscal years, exchange rates, dimensions, and settings (D-095)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar, Final

from pydantic import Field

from app.modules.finance.enums import PartnerKind, PeriodStatus
from app.modules.organizations.interface import RecordStatus
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, CurrencyCode, Name
from app.shared.schemas.money import DecimalText, PlainDecimal
from app.shared.services.postings import JournalType

START_YEAR_RANGE: Final = (2000, 2100)

type Rate = Annotated[DecimalText, Field(gt=0, max_digits=18, decimal_places=8)]
type Threshold = Annotated[DecimalText, Field(ge=0, max_digits=19, decimal_places=4)]


class JournalCreate(RequestSchema):
    """At least one name is required. The first journal of a type becomes its default."""

    code: Code = Field(description="The start of its entries' numbers", examples=["GEN"])
    name_en: Name | None = None
    name_ar: Name | None = None
    journal_type: JournalType


class JournalUpdate(UpdateSchema):
    """`code` is fixed once an entry has a number with it."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class JournalSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class JournalRead(JournalSummary):
    journal_type: JournalType
    is_default: bool = Field(description="Postings of its type made by other modules go to it")
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class FiscalYearCreate(RequestSchema):
    """Twelve monthly periods, from the month the organization's fiscal year starts in."""

    start_year: int = Field(
        ge=START_YEAR_RANGE[0],
        le=START_YEAR_RANGE[1],
        description="The year it starts in",
        examples=[2027],
    )


class AccountingPeriodRead(ResponseSchema):
    id: uuid.UUID
    period_no: int
    start_date: date
    end_date: date
    status: PeriodStatus
    locked_at: datetime | None
    locked_by: UserSummary | None
    version: int


class FiscalYearRead(ResponseSchema):
    id: uuid.UUID
    name: str
    start_date: date
    end_date: date
    periods: list[AccountingPeriodRead]
    created_at: datetime


class ExchangeRateCreate(RequestSchema):
    currency_code: CurrencyCode
    rate_date: date
    rate: Rate = Field(
        description="What one unit of it is worth in the base currency", examples=["50.12500000"]
    )


class ExchangeRateUpdate(UpdateSchema):
    """Posted entries keep the rate they were posted at."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"rate"})

    rate: Rate | None = None


class ExchangeRateRead(ResponseSchema):
    id: uuid.UUID
    currency_code: str
    rate_date: date
    rate: PlainDecimal
    version: int
    created_at: datetime
    updated_at: datetime


class AnalyticAccountRead(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    source_type: str
    source_id: uuid.UUID
    status: RecordStatus


class FinancePartnerRead(ResponseSchema):
    id: uuid.UUID
    partner_kind: PartnerKind
    name_en: str | None
    name_ar: str | None
    source_type: str
    source_id: uuid.UUID
    status: RecordStatus


class FinanceSettingsUpdate(RequestSchema):
    dual_control_threshold: Threshold | None = Field(
        description="In the base currency. Whoever prepared an entry above it can't post it."
        " Null: whoever prepared an entry never posts it."
    )


class FinanceSettingsRead(ResponseSchema):
    base_currency_code: str
    dual_control_threshold: PlainDecimal | None

    @classmethod
    def of(cls, base_currency_code: str, threshold: Decimal | None) -> FinanceSettingsRead:
        return cls(base_currency_code=base_currency_code, dual_control_threshold=threshold)
