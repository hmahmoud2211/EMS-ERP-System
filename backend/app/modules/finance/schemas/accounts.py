"""Schemas for the chart of accounts and the account roles (D-095)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.finance.enums import AccountRole, AccountSubtype, AccountType
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, CurrencyCode, Name


class AccountCreate(RequestSchema):
    """At least one name is required. An account under another has its type."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    parent_id: uuid.UUID | None = None
    account_type: AccountType
    subtype: AccountSubtype | None = Field(
        default=None, description="Required for a postable account. It must fit the type."
    )
    is_postable: bool = Field(
        default=True, description="Whether entries may use it. Only then can nothing be under it."
    )
    currency_code: CurrencyCode | None = Field(
        default=None, description="Its lines are in this currency only. Null: in any."
    )


class AccountUpdate(UpdateSchema):
    """`parent_id` moves the account with everything under it. `is_postable` and `currency_code`
    are fixed once an entry has used the account."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "is_postable"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    parent_id: uuid.UUID | None = None
    subtype: AccountSubtype | None = None
    is_postable: bool | None = None
    currency_code: CurrencyCode | None = None


class AccountSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class AccountRead(AccountSummary):
    account_type: AccountType
    subtype: AccountSubtype | None
    parent: AccountSummary | None
    is_postable: bool
    currency_code: str | None
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class AccountRoleRead(ResponseSchema):
    role: AccountRole
    account_types: list[AccountType] = Field(description="The types its account may have")
    account: AccountSummary | None


class AccountRoleUpdate(RequestSchema):
    account_id: uuid.UUID
