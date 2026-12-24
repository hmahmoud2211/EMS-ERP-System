"""The details of a bank account in a request and a response (D-101, D-166).

The number goes in once and never comes back here: a response shows its last characters.
"""

import re
from typing import Annotated, Final

from pydantic import Field, StringConstraints, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

from app.shared.models.bank_accounts import AccountNumberType
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import CurrencyCode, Name, PlainNumber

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


class BankDetailsCreate(RequestSchema):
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


class BankDetailsRead(ResponseSchema):
    bank_name: str
    holder_name: str
    number_type: AccountNumberType
    number_ending: str | None = Field(
        description="Its last four characters. Null for a number too short to show a part of"
    )
    swift_code: str | None
    currency_code: str | None


class BankAccountNumberRead(ResponseSchema):
    number: str
