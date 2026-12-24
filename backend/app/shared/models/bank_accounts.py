"""A bank account that somebody is paid to: an employee's, or a supplier's (D-101, D-166).

Restricted data (SECURITY §7): the number is sealed (`app.shared.services.sealed`), and an audit
policy with `REDACTED_DETAILS` says that an account changed, never where it is.
"""

from enum import StrEnum
from typing import Final

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, LargeBinary, String
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.shared.models.columns import enum_check

NUMBER_ENDING_LENGTH: Final = 4
REDACTED_DETAILS: Final = frozenset(
    {"bank_name", "holder_name", "number_sealed", "number_ending", "swift_code"}
)


class AccountNumberType(StrEnum):
    IBAN = "iban"
    # The bank's own number, where there is no IBAN.
    LOCAL = "local"


class BankDetailsMixin:
    """Its number never changes: another number is another account. So whatever was paid to this one
    can always name it."""

    bank_name: Mapped[str] = mapped_column(String(200))
    # As the bank has it.
    holder_name: Mapped[str] = mapped_column(String(200))
    number_type: Mapped[str] = mapped_column(String(10))
    # Sealed with DATA_ENCRYPTION_KEYS and bound to this row.
    number_sealed: Mapped[bytes] = mapped_column(LargeBinary)
    # To tell one account from another. Null for a number too short to show a part of.
    number_ending: Mapped[str | None] = mapped_column(String(NUMBER_ENDING_LENGTH))
    swift_code: Mapped[str | None] = mapped_column(String(11))

    @declared_attr
    def currency_code(cls) -> Mapped[str | None]:  # noqa: N805  # SQLAlchemy passes the class.
        return mapped_column(CHAR(3), ForeignKey("currencies.code"))


def bank_details_rules() -> tuple[CheckConstraint, ...]:
    return (enum_check("number_type", AccountNumberType),)


def number_ending(number: str) -> str | None:
    """Its last characters, if most of it stays hidden."""
    long_enough = len(number) >= 2 * NUMBER_ENDING_LENGTH
    return number[-NUMBER_ENDING_LENGTH:] if long_enough else None
