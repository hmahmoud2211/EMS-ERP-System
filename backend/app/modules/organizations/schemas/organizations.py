"""Schemas for companies and legal entities."""

import uuid
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.organizations.enums import OrganizationLocale, RecordStatus
from app.modules.organizations.schemas.common import OrganizationSummary, StructureRead
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import (
    Code,
    CountryCode,
    CurrencyCode,
    Name,
    RegistrationNumber,
    Timezone,
)

FiscalMonth = Annotated[int, Field(ge=1, le=12)]


class OrganizationCreate(RequestSchema):
    """At least one legal name is required. `base_currency_code` cannot be changed later."""

    code: Code
    legal_name_en: Name | None = None
    legal_name_ar: Name | None = None
    trade_name_en: Name | None = None
    trade_name_ar: Name | None = None
    tax_registration_no: RegistrationNumber | None = None
    commercial_registration_no: RegistrationNumber | None = None
    country_code: CountryCode
    base_currency_code: CurrencyCode
    timezone: Timezone
    default_locale: OrganizationLocale
    fiscal_year_start_month: FiscalMonth
    parent_organization_id: uuid.UUID | None = None


class OrganizationUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"code", "country_code", "timezone", "default_locale", "fiscal_year_start_month"}
    )

    code: Code | None = None
    legal_name_en: Name | None = None
    legal_name_ar: Name | None = None
    trade_name_en: Name | None = None
    trade_name_ar: Name | None = None
    tax_registration_no: RegistrationNumber | None = None
    commercial_registration_no: RegistrationNumber | None = None
    country_code: CountryCode | None = None
    timezone: Timezone | None = None
    default_locale: OrganizationLocale | None = None
    fiscal_year_start_month: FiscalMonth | None = None
    parent_organization_id: uuid.UUID | None = None


class OrganizationListItem(ResponseSchema):
    id: uuid.UUID
    code: str
    legal_name_en: str | None
    legal_name_ar: str | None
    country_code: str
    base_currency_code: str
    status: RecordStatus
    version: int


class OrganizationRead(StructureRead):
    legal_name_en: str | None
    legal_name_ar: str | None
    trade_name_en: str | None
    trade_name_ar: str | None
    tax_registration_no: str | None
    commercial_registration_no: str | None
    country_code: str
    base_currency_code: str
    timezone: str
    default_locale: OrganizationLocale
    fiscal_year_start_month: int
    parent_organization: OrganizationSummary | None
