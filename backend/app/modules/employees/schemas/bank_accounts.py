"""Schemas for the accounts an employee is paid to (D-101)."""

from typing import ClassVar

from app.modules.employees.schemas.background import PartRead
from app.shared.schemas.bank_accounts import BankDetailsCreate, BankDetailsRead, SwiftCode
from app.shared.schemas.base import ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Name


class BankAccountCreate(BankDetailsCreate):
    """The employee's first account is the primary one."""


class BankAccountUpdate(UpdateSchema):
    """Another number is another account: add it, and remove this one."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"bank_name", "holder_name"})

    bank_name: Name | None = None
    holder_name: Name | None = None
    swift_code: SwiftCode | None = None
    currency_code: CurrencyCode | None = None


class BankAccountRead(BankDetailsRead, PartRead):
    is_primary: bool


class BankAccountList(ResponseSchema):
    """The primary one first."""

    items: list[BankAccountRead]
