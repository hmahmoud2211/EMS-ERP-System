"""Suppliers, what they supply, whom to talk to there, and how they did (DATABASE_SCHEMA §19,
D-166). They are the whole organization's."""

import uuid
from datetime import date, datetime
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

from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.enums import SupplierApproval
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

# The entity type of a supplier, for its number, its search results, its documents, and the
# ledger's partner.
SUPPLIER: Final = "procurement.supplier"
NOTES_MAX_LENGTH: Final = 4000
APPROVAL_NOTE_MAX_LENGTH: Final = 500
DAYS_RANGE: Final = (0, 730)
SCORE_RANGE: Final = (1, 5)
SCORES: Final = ("quality", "delivery", "price", "service")


class SupplierCategory(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """What suppliers are sorted by, as the organization chooses: none come with the system."""

    __tablename__ = "supplier_categories"
    __audit__ = AuditPolicy("procurement.supplier_category")

    code: Mapped[str] = mapped_column(String(20))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


class Supplier(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "suppliers"
    __audit__ = AuditPolicy(SUPPLIER)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    name_en: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    name_ar: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    # As the supplier states them: nothing here checks them with an authority.
    tax_registration_no: Mapped[str | None] = mapped_column(String(50))
    commercial_registration_no: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(30))
    website: Mapped[str | None] = mapped_column(String(200))
    country_code: Mapped[str | None] = mapped_column(ForeignKey("countries.code"))
    city: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(String(300))
    # What it usually asks to be paid in. None: the organization's base currency.
    currency_code: Mapped[str | None] = mapped_column(ForeignKey("currencies.code"))
    # How many days after its invoice it is paid, and what else was agreed.
    payment_terms_days: Mapped[int | None] = mapped_column(SmallInteger)
    payment_terms_note: Mapped[str | None] = mapped_column(String(300))
    # How many days it usually takes from an order. A price may state its own.
    lead_time_days: Mapped[int | None] = mapped_column(SmallInteger)
    notes: Mapped[str | None] = mapped_column(Text)
    # The approved list.
    approval_status: Mapped[str] = mapped_column(
        String(20), server_default=SupplierApproval.UNREVIEWED.value
    )
    approval_decided_at: Mapped[datetime | None]
    approval_decided_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    approval_note: Mapped[str | None] = mapped_column(String(APPROVAL_NOTE_MAX_LENGTH))
    # The supplier as the ledger knows it (D-095).
    finance_partner_id: Mapped[uuid.UUID]
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)
    search_text: Mapped[str] = search_column("number", "name_en", "name_ar", "tax_registration_no")

    __table_args__ = (
        same_organization("finance_partner_id", "finance_partners"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "tax_registration_no"),
        UniqueConstraint("organization_id", "id"),
        search_index(),
        any_present("name_present", "name_en", "name_ar"),
        between("payment_terms_days", DAYS_RANGE),
        between("lead_time_days", DAYS_RANGE),
        enum_check("approval_status", SupplierApproval),
        CheckConstraint(
            "(approval_status = 'unreviewed') = (approval_decided_at IS NULL)"
            " AND (approval_decided_at IS NULL) = (approval_decided_by_id IS NULL)",
            name="approval_decided_by_somebody",
        ),
        CheckConstraint(
            "approval_status <> 'refused' OR approval_note IS NOT NULL", name="refusal_has_a_reason"
        ),
        enum_check("status", RecordStatus),
        CheckConstraint(f"char_length(notes) <= {NOTES_MAX_LENGTH}", name="notes_length"),
    )


class SupplierCategoryLink(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """One of the categories a supplier is in."""

    __tablename__ = "supplier_category_links"
    __audit__ = AuditPolicy("procurement.supplier_category_link")

    supplier_id: Mapped[uuid.UUID]
    category_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization(
            *("supplier_id", "suppliers", "CASCADE"), name="fk_supplier_category_links_supplier"
        ),
        same_organization(
            "category_id", "supplier_categories", name="fk_supplier_category_links_category"
        ),
        UniqueConstraint("supplier_id", "category_id"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "category_id"),
    )


class SupplierContact(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Somebody who works there. Their data is personal: only what business with them needs."""

    __tablename__ = "supplier_contacts"
    __audit__ = AuditPolicy("procurement.supplier_contact")

    supplier_id: Mapped[uuid.UUID]
    name: Mapped[str] = mapped_column(String(200))
    job_title: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(30))
    mobile: Mapped[str | None] = mapped_column(String(30))
    # Whom to call first: one for each supplier.
    is_primary: Mapped[bool] = mapped_column(server_default=false())
    # False for somebody who has left.
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        same_organization("supplier_id", "suppliers", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        # What a request for quotation will refer to, so that its contact is its supplier's.
        UniqueConstraint("organization_id", "supplier_id", "id"),
        Index(
            "uq_supplier_contacts_primary",
            "supplier_id",
            unique=True,
            postgresql_where=text("is_primary"),
        ),
        CheckConstraint("active OR NOT is_primary", name="primary_is_active"),
    )


class SupplierEvaluation(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """How the supplier did, as somebody here judged it on a day: 5 is the best. It isn't changed
    later, only removed."""

    __tablename__ = "supplier_evaluations"
    __audit__ = AuditPolicy("procurement.supplier_evaluation")

    supplier_id: Mapped[uuid.UUID]
    evaluated_on: Mapped[date]
    quality: Mapped[int] = mapped_column(SmallInteger)
    delivery: Mapped[int] = mapped_column(SmallInteger)
    price: Mapped[int] = mapped_column(SmallInteger)
    service: Mapped[int] = mapped_column(SmallInteger)
    comment: Mapped[str | None] = mapped_column(String(1000))

    __table_args__ = (
        same_organization("supplier_id", "suppliers", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        Index("ix_supplier_evaluations_supplier", "organization_id", "supplier_id", "evaluated_on"),
        *(between(score, SCORE_RANGE) for score in SCORES),
    )
