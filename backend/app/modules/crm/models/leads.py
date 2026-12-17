"""Leads: somebody who may need something, not yet a customer (DATABASE_SCHEMA §17, D-122)."""

import uuid
from decimal import Decimal
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.crm.enums import LeadStatus
from app.modules.crm.models.customers import NOTES_MAX_LENGTH
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

LEAD: Final = "crm.lead"
MONEY: Final = Numeric(19, 4)


def value_rules() -> tuple[CheckConstraint, ...]:
    """An estimated value has its currency, and isn't negative."""
    return (
        CheckConstraint(
            "(estimated_value IS NULL) = (currency_code IS NULL)", name="value_has_currency"
        ),
        CheckConstraint("estimated_value >= 0", name="value_not_negative"),
    )


class Lead(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "leads"
    __audit__ = AuditPolicy(LEAD)

    number: Mapped[str] = mapped_column(String(40))
    # What they need, in a few words.
    subject: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), server_default=LeadStatus.NEW.value)
    company_name: Mapped[str | None] = mapped_column(String(200))
    contact_name: Mapped[str | None] = mapped_column(String(200))
    job_title: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(30))
    city: Mapped[str | None] = mapped_column(String(100))
    source_id: Mapped[uuid.UUID | None]
    # The sales representative who follows it up.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    estimated_value: Mapped[Decimal | None] = mapped_column(MONEY)
    currency_code: Mapped[str | None] = mapped_column(ForeignKey("currencies.code"))
    notes: Mapped[str | None] = mapped_column(Text)
    # Whom it became, or who it was from the start.
    customer_id: Mapped[uuid.UUID | None]
    disqualified_reason: Mapped[str | None] = mapped_column(String(500))
    search_text: Mapped[str] = search_column("number", "subject", "company_name", "contact_name")

    __table_args__ = (
        same_organization("source_id", "lead_sources"),
        same_organization("customer_id", "customers"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "owner_user_id", "status"),
        Index(None, "organization_id", "source_id"),
        Index(None, "organization_id", "customer_id"),
        search_index(),
        enum_check("status", LeadStatus),
        any_present("somebody", "company_name", "contact_name", "customer_id"),
        CheckConstraint(
            "status <> 'qualified' OR customer_id IS NOT NULL", name="qualified_has_customer"
        ),
        CheckConstraint(
            "(status = 'disqualified') = (disqualified_reason IS NOT NULL)",
            name="disqualified_has_reason",
        ),
        CheckConstraint(f"char_length(notes) <= {NOTES_MAX_LENGTH}", name="notes_length"),
        *value_rules(),
    )
