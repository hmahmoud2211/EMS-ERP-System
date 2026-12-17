"""Approved requests for a service, for a department to do (DATABASE_SCHEMA §24, D-111)."""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.employee_services.enums import PENDING, OrderStatus
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of an order, for its notifications and its files.
SERVICE_ORDER: Final = "employee_services.order"
NOTE_MAX_LENGTH: Final = 2000
_PENDING: Final = f"status IN ({', '.join(f"'{status}'" for status in PENDING)})"


class ServiceOrder(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "service_orders"
    __audit__ = AuditPolicy(SERVICE_ORDER)

    employee_service_id: Mapped[uuid.UUID]
    generic_request_id: Mapped[uuid.UUID]
    # The request's: one number for the whole way.
    number: Mapped[str] = mapped_column(String(40))
    requester_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # Who did the service when it was asked for, and does this, whoever does it since.
    department_id: Mapped[uuid.UUID]
    status: Mapped[str] = mapped_column(String(20), server_default=OrderStatus.OPEN.value)
    # Who does it, or did.
    assignee_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    due_on: Mapped[date | None]
    closed_at: Mapped[datetime | None]
    # To the requester: where to fetch it, or why it can't be done.
    note: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        same_organization("employee_service_id", "employee_services"),
        same_organization("generic_request_id", "generic_requests"),
        same_organization("department_id", "departments"),
        UniqueConstraint("organization_id", "generic_request_id"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "department_id", "status"),
        Index(None, "organization_id", "requester_user_id"),
        Index(None, "organization_id", "employee_service_id"),
        enum_check("status", OrderStatus),
        CheckConstraint("(status = 'open') = (assignee_user_id IS NULL)", name="assignee_matches"),
        CheckConstraint(f"({_PENDING}) = (closed_at IS NULL)", name="closed_at_matches"),
        CheckConstraint("status <> 'declined' OR note IS NOT NULL", name="declined_says_why"),
        CheckConstraint(f"char_length(note) <= {NOTE_MAX_LENGTH}", name="note_length"),
    )
