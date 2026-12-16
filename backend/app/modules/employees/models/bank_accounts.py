"""The accounts an employee is paid to (DATABASE_SCHEMA §15, D-101). Restricted data: the number is
sealed, and the audit trail says that an account changed, never whose or where it is."""

import uuid
from typing import Final

from sqlalchemy import CHAR, ForeignKey, Index, LargeBinary, String, UniqueConstraint, false, text
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.employees.enums import AccountNumberType
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

NUMBER_ENDING_LENGTH: Final = 4


class BankAccount(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Its number never changes: another number is another account. So whatever was paid to this one
    can always name it."""

    __tablename__ = "employee_bank_accounts"
    __audit__ = AuditPolicy(
        "employees.bank_account",
        redacted=frozenset(
            {"bank_name", "holder_name", "number_sealed", "number_ending", "swift_code"}
        ),
    )

    employee_id: Mapped[uuid.UUID]
    bank_name: Mapped[str] = mapped_column(String(200))
    # As the bank has it.
    holder_name: Mapped[str] = mapped_column(String(200))
    number_type: Mapped[str] = mapped_column(String(10))
    # Sealed with DATA_ENCRYPTION_KEYS and bound to this row (`services/sealed.py`).
    number_sealed: Mapped[bytes] = mapped_column(LargeBinary)
    # To tell one account from another. Null for a number too short to show a part of.
    number_ending: Mapped[str | None] = mapped_column(String(NUMBER_ENDING_LENGTH))
    swift_code: Mapped[str | None] = mapped_column(String(11))
    currency_code: Mapped[str | None] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # The one they are paid to.
    is_primary: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        Index(
            "uq_employee_bank_accounts_primary",
            "employee_id",
            unique=True,
            postgresql_where=text("is_primary"),
        ),
        enum_check("number_type", AccountNumberType),
    )
