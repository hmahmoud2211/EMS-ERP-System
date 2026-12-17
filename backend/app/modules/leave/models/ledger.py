"""The leave ledger (DATABASE_SCHEMA §15, D-107): every change of every balance.

A balance is the sum of its entries and is kept nowhere else. Entries are only ever added: a
database trigger refuses to change or delete one, and what was wrong is put right by another.
"""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models.requests import REASON_MAX_LENGTH
from app.modules.leave.models.types import DAYS
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin


class LeaveLedgerEntry(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "leave_ledger_entries"
    __audit__ = AuditPolicy("leave.ledger_entry")

    employee_id: Mapped[uuid.UUID]
    leave_type_id: Mapped[uuid.UUID]
    kind: Mapped[str] = mapped_column(String(20))
    # The day it counts from, which may be past or to come. `created_at` is when it was written.
    effective_on: Mapped[date]
    # Given with a plus, taken with a minus.
    days: Mapped[Decimal] = mapped_column(DAYS)
    # Of usage.
    leave_request_id: Mapped[uuid.UUID | None]
    # Of an adjustment.
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        same_organization("employee_id", "employees"),
        same_organization("leave_type_id", "leave_types"),
        same_organization("leave_request_id", "leave_requests"),
        Index(None, "organization_id", "employee_id", "leave_type_id", "effective_on"),
        Index(None, "organization_id", "leave_type_id"),
        Index(None, "organization_id", "leave_request_id"),
        enum_check("kind", LeaveEntryKind),
        CheckConstraint("days <> 0", name="days_not_zero"),
        CheckConstraint(
            f"(leave_request_id IS NOT NULL) = (kind = '{LeaveEntryKind.USAGE.value}')",
            name="usage_of_a_request",
        ),
        CheckConstraint(
            f"(reason IS NOT NULL) = (kind = '{LeaveEntryKind.ADJUSTMENT.value}')",
            name="reason_of_an_adjustment",
        ),
    )
