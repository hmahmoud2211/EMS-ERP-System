"""The accounts an employee is paid to (DATABASE_SCHEMA §15, D-101). Restricted data: the number is
sealed, and the audit trail says that an account changed, never whose or where it is."""

import uuid

from sqlalchemy import Index, UniqueConstraint, false, text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.bank_accounts import REDACTED_DETAILS, BankDetailsMixin, bank_details_rules
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import same_organization
from app.shared.models.tenant import TenantMixin


class BankAccount(
    UuidPrimaryKeyMixin,
    TenantMixin,
    BankDetailsMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    __tablename__ = "employee_bank_accounts"
    __audit__ = AuditPolicy("employees.bank_account", redacted=REDACTED_DETAILS)

    employee_id: Mapped[uuid.UUID]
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
        *bank_details_rules(),
    )
