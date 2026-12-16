"""Schemas for the accounts an employee is paid to (D-101).

The number goes in once and never comes back here: a response shows its last characters.
"""

import re
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

from app.modules.employees.enums import AccountNumberType
from app.modules.employees.schemas.background import PartRead
from app.modules.employees.schemas.shared import PlainNumber
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Name

# ISO 13616: the country, two check digits, and up to 30 characters of the country's own.
_IBAN: Final = re.compile(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}")

AccountNumber = Annotated[PlainNumber, StringConstraints(pattern=r"^[A-Za-z0-9]{5,34}$")]
# ISO 9362: the bank, its country, its place, and perhaps the branch.
SwiftCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        pattern=r"^[A-Za-z]{6}[A-Za-z0-9]{2}([A-Za-z0-9]{3})?$",
    ),
]


def is_iban(number: str) -> bool:
    """Whether its check digits fit, so a mistyped character is found before anybody is paid."""
    if not _IBAN.fullmatch(number):
        return False
    moved = number[4:] + number[:4]
    return int("".join(str(int(character, 36)) for character in moved)) % 97 == 1


class BankAccountCreate(RequestSchema):
    """The employee's first account is the primary one."""

    bank_name: Name
    holder_name: Name = Field(description="As the bank has it")
    # Before the number, which is checked by its type.
    number_type: AccountNumberType
    number: AccountNumber
    swift_code: SwiftCode | None = None
    currency_code: CurrencyCode | None = None

    @field_validator("number")
    @classmethod
    def _check_digits(cls, number: str, info: ValidationInfo) -> str:
        if info.data.get("number_type") == AccountNumberType.IBAN and not is_iban(number):
            raise PydanticCustomError("iban", "The check digits don't fit")
        return number


class BankAccountUpdate(UpdateSchema):
    """Another number is another account: add it, and remove this one."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"bank_name", "holder_name"})

    bank_name: Name | None = None
    holder_name: Name | None = None
    swift_code: SwiftCode | None = None
    currency_code: CurrencyCode | None = None


class BankAccountRead(PartRead):
    bank_name: str
    holder_name: str
    number_type: AccountNumberType
    number_ending: str | None = Field(
        description="Its last four characters. Null for a number too short to show a part of"
    )
    swift_code: str | None
    currency_code: str | None
    is_primary: bool


class BankAccountList(ResponseSchema):
    """The primary one first."""

    items: list[BankAccountRead]


class BankAccountNumberRead(ResponseSchema):
    number: str
