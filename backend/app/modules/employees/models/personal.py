"""An employee's personal details and emergency contacts (DATABASE_SCHEMA §15, D-100).

They are kept apart from `employees`, so the everyday record never carries restricted data, and
they have their own permissions. The audit trail says that they changed, never their values.
"""

import uuid
from datetime import date
from typing import Final

from sqlalchemy import CHAR, ForeignKey, Index, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.employees.enums import Gender, MaritalStatus, Relationship
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

PERSONAL_FIELDS: Final = (
    "date_of_birth",
    "gender",
    "marital_status",
    "nationality_code",
    "personal_email",
    "personal_phone",
    "home_address",
)


class PersonalDetails(TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """One row per employee at most: an employee without one has no personal details recorded."""

    __tablename__ = "employee_personal_details"
    __audit__ = AuditPolicy(
        "employees.personal_details",
        redacted=frozenset({*PERSONAL_FIELDS, "national_id_sealed"}),
        entity_id="employee_id",
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, sort_order=-100)
    # Sealed with DATA_ENCRYPTION_KEYS and bound to the employee (`services/national_ids.py`).
    national_id_sealed: Mapped[bytes | None] = mapped_column(LargeBinary)
    date_of_birth: Mapped[date | None]
    gender: Mapped[str | None] = mapped_column(String(10))
    marital_status: Mapped[str | None] = mapped_column(String(10))
    nationality_code: Mapped[str | None] = mapped_column(CHAR(2), ForeignKey("countries.code"))
    personal_email: Mapped[str | None] = mapped_column(String(254))
    personal_phone: Mapped[str | None] = mapped_column(String(30))
    home_address: Mapped[str | None] = mapped_column(String(300))

    @property
    def has_national_id(self) -> bool:
        return self.national_id_sealed is not None

    __table_args__ = (
        same_organization("employee_id", "employees"),
        Index(None, "organization_id", "employee_id"),
        enum_check("gender", Gender),
        enum_check("marital_status", MaritalStatus),
    )


class EmergencyContact(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Whom to call if something happens to the employee."""

    __tablename__ = "emergency_contacts"
    __audit__ = AuditPolicy(
        "employees.emergency_contact",
        redacted=frozenset({"name", "relationship", "phone", "other_phone"}),
    )

    employee_id: Mapped[uuid.UUID]
    name: Mapped[str] = mapped_column(String(200))
    relationship: Mapped[str] = mapped_column(String(20))
    phone: Mapped[str] = mapped_column(String(30))
    other_phone: Mapped[str | None] = mapped_column(String(30))

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        enum_check("relationship", Relationship),
    )
