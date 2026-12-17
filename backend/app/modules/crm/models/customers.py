"""Customers, the people to talk to there, and how satisfied they are (DATABASE_SCHEMA §17, D-121).

A customer is its account manager's: scopes reach it through them (PERMISSIONS §3).
"""

import uuid
from datetime import date
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.crm.enums import CustomerKind
from app.modules.organizations.interface import RecordStatus
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of a customer, for its number, its search results, and the ledger's partner.
CUSTOMER: Final = "crm.customer"
NOTES_MAX_LENGTH: Final = 4000
SCORE_RANGE: Final = (1, 5)


class Customer(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "customers"
    __audit__ = AuditPolicy(CUSTOMER)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    kind: Mapped[str] = mapped_column(String(20), sort_order=-84)
    name_en: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    name_ar: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    segment_id: Mapped[uuid.UUID | None]
    # The account manager.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # As the customer states them: nothing here checks them with an authority.
    tax_registration_no: Mapped[str | None] = mapped_column(String(50))
    commercial_registration_no: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(30))
    website: Mapped[str | None] = mapped_column(String(200))
    country_code: Mapped[str | None] = mapped_column(ForeignKey("countries.code"))
    city: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(String(300))
    # What it is usually quoted in. None: the organization's base currency.
    currency_code: Mapped[str | None] = mapped_column(ForeignKey("currencies.code"))
    notes: Mapped[str | None] = mapped_column(Text)
    # The customer as the ledger knows it (D-095).
    finance_partner_id: Mapped[uuid.UUID]
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)
    search_text: Mapped[str] = search_column("number", "name_en", "name_ar", "tax_registration_no")

    __table_args__ = (
        same_organization("segment_id", "customer_segments"),
        same_organization("finance_partner_id", "finance_partners"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "tax_registration_no"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "owner_user_id"),
        Index(None, "organization_id", "segment_id"),
        search_index(),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("kind", CustomerKind),
        enum_check("status", RecordStatus),
        CheckConstraint(f"char_length(notes) <= {NOTES_MAX_LENGTH}", name="notes_length"),
    )


class CustomerContact(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Somebody who works there. Their data is personal: only what business with them needs."""

    __tablename__ = "customer_contacts"
    __audit__ = AuditPolicy("crm.customer_contact")

    customer_id: Mapped[uuid.UUID]
    name: Mapped[str] = mapped_column(String(200))
    job_title: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(30))
    mobile: Mapped[str | None] = mapped_column(String(30))
    # Whom to call first: one for each customer.
    is_primary: Mapped[bool] = mapped_column(server_default=false())
    # False for somebody who has left.
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        same_organization("customer_id", "customers", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        # What an opportunity refers to, so that its contact is always its customer's.
        UniqueConstraint("organization_id", "customer_id", "id"),
        Index(
            "uq_customer_contacts_primary",
            "customer_id",
            unique=True,
            postgresql_where=text("is_primary"),
        ),
        CheckConstraint("active OR NOT is_primary", name="primary_is_active"),
    )


class CustomerRating(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """How satisfied the customer said it was on a day, from 1 to 5."""

    __tablename__ = "customer_ratings"
    __audit__ = AuditPolicy("crm.customer_rating")

    customer_id: Mapped[uuid.UUID]
    contact_id: Mapped[uuid.UUID | None]
    rated_on: Mapped[date]
    score: Mapped[int] = mapped_column(SmallInteger)
    comment: Mapped[str | None] = mapped_column(String(1000))

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        same_organization("customer_id", "customers", ondelete="CASCADE"),
        same_organization("contact_id", "customer_contacts"),
        Index(None, "organization_id", "customer_id", "rated_on"),
        Index(None, "organization_id", "contact_id"),
        between("score", SCORE_RANGE),
    )
