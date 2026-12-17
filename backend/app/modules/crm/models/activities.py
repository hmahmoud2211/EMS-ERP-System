"""What was said and done with a customer, and what is planned (DATABASE_SCHEMA §17, D-122)."""

import uuid
from datetime import datetime
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.crm.enums import ActivityKind, ActivityStatus
from app.modules.crm.models.customers import NOTES_MAX_LENGTH
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

ACTIVITY: Final = "crm.activity"
# Up to two weeks before.
REMINDER_MINUTES: Final = (0, 14 * 24 * 60)


class CrmActivity(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A call, a meeting, or a follow-up, with a lead or a customer. A lead's stay with it when it
    becomes a customer, and are the customer's too from then on."""

    __tablename__ = "crm_activities"
    __audit__ = AuditPolicy(ACTIVITY)

    kind: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(10), server_default=ActivityStatus.PLANNED.value)
    # When it is planned, or when it was.
    scheduled_at: Mapped[datetime]
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    customer_id: Mapped[uuid.UUID | None]
    contact_id: Mapped[uuid.UUID | None]
    lead_id: Mapped[uuid.UUID | None]
    opportunity_id: Mapped[uuid.UUID | None]
    notes: Mapped[str | None] = mapped_column(Text)
    # What came of it.
    result: Mapped[str | None] = mapped_column(Text)
    done_at: Mapped[datetime | None]
    remind_minutes_before: Mapped[int | None] = mapped_column(SmallInteger)
    # The time it was last reminded of: one that moves is reminded of again.
    reminded_for: Mapped[datetime | None]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        same_organization("customer_id", "customers"),
        same_organization("lead_id", "leads"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "contact_id"],
            [
                "customer_contacts.organization_id",
                "customer_contacts.customer_id",
                "customer_contacts.id",
            ],
        ),
        Index(None, "organization_id", "customer_id", "scheduled_at"),
        Index(None, "organization_id", "lead_id", "scheduled_at"),
        Index(None, "organization_id", "opportunity_id", "scheduled_at"),
        Index(None, "organization_id", "contact_id"),
        Index(None, "organization_id", "owner_user_id", "status", "scheduled_at"),
        Index(
            "ix_crm_activities_to_remind_of",
            "scheduled_at",
            postgresql_where=text("status = 'planned' AND remind_minutes_before IS NOT NULL"),
        ),
        enum_check("kind", ActivityKind),
        enum_check("status", ActivityStatus),
        any_present("with_somebody", "customer_id", "lead_id"),
        CheckConstraint(
            "customer_id IS NOT NULL OR (opportunity_id IS NULL AND contact_id IS NULL)",
            name="of_a_customer",
        ),
        CheckConstraint("(status = 'done') = (done_at IS NOT NULL)", name="done_has_time"),
        between("remind_minutes_before", REMINDER_MINUTES),
        CheckConstraint(f"char_length(notes) <= {NOTES_MAX_LENGTH}", name="notes_length"),
        CheckConstraint(f"char_length(result) <= {NOTES_MAX_LENGTH}", name="result_length"),
    )
