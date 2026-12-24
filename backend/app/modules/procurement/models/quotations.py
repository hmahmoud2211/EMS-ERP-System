"""What suppliers quote, and the quotation that was selected (DATABASE_SCHEMA §19,
BUSINESS_WORKFLOWS B4 and B5, D-168). Confidential (SECURITY §7): one supplier's quotation is never
shown to another."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.models.prices import AMOUNT
from app.modules.procurement.models.suppliers import DAYS_RANGE
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of a supplier's quotation, for its documents.
SUPPLIER_QUOTATION: Final = "procurement.supplier_quotation"
QUOTATION_NOTES_MAX_LENGTH: Final = 4000
SELECTION_REASON_MAX_LENGTH: Final = 1000


class SupplierQuotation(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """The one quotation of a supplier that was asked, before tax. It is corrected until one is
    selected, and stays as it is from then on."""

    __tablename__ = "supplier_quotations"
    __audit__ = AuditPolicy(
        SUPPLIER_QUOTATION, redacted=frozenset({"delivery_cost", "lines_total", "total"})
    )

    rfq_id: Mapped[uuid.UUID]
    supplier_id: Mapped[uuid.UUID]
    # The supplier's own number for it.
    reference: Mapped[str | None] = mapped_column(String(100))
    received_on: Mapped[date]
    # The last day it holds. None: the supplier didn't say.
    valid_until: Mapped[date | None]
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # For everything, beside the prices.
    delivery_cost: Mapped[Decimal] = mapped_column(AMOUNT, server_default="0")
    lines_total: Mapped[Decimal] = mapped_column(AMOUNT)
    total: Mapped[Decimal] = mapped_column(AMOUNT)
    lead_time_days: Mapped[int | None] = mapped_column(SmallInteger)
    payment_terms_days: Mapped[int | None] = mapped_column(SmallInteger)
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # From a supplier that was asked.
        ForeignKeyConstraint(
            ["organization_id", "rfq_id", "supplier_id"],
            ["rfq_suppliers.organization_id", "rfq_suppliers.rfq_id", "rfq_suppliers.supplier_id"],
            name="fk_supplier_quotations_asked_supplier",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("rfq_id", "supplier_id"),
        # What a selection refers to, so that it is of the same request for quotation.
        UniqueConstraint("organization_id", "rfq_id", "id"),
        # What an order refers to, so that the quotation is its supplier's.
        UniqueConstraint("organization_id", "supplier_id", "id"),
        CheckConstraint("delivery_cost >= 0 AND lines_total >= 0", name="never_negative"),
        CheckConstraint("total = lines_total + delivery_cost", name="total_adds_up"),
        CheckConstraint("valid_until >= received_on", name="valid_when_received"),
        between("lead_time_days", DAYS_RANGE),
        between("payment_terms_days", DAYS_RANGE),
        CheckConstraint(f"char_length(notes) <= {QUOTATION_NOTES_MAX_LENGTH}", name="notes_length"),
    )


class SupplierQuotationLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """What the supplier asks for one of a line. A line without one wasn't quoted."""

    __tablename__ = "supplier_quotation_lines"
    __audit__ = AuditPolicy(
        "procurement.supplier_quotation_line", redacted=frozenset({"unit_price"})
    )

    quotation_id: Mapped[uuid.UUID]
    rfq_line_id: Mapped[uuid.UUID]
    unit_price: Mapped[Decimal] = mapped_column(AMOUNT)
    # Such as the make that is offered.
    note: Mapped[str | None] = mapped_column(String(500))

    __table_args__ = (
        same_organization(
            *("quotation_id", "supplier_quotations", "CASCADE"),
            name="fk_supplier_quotation_lines_quotation",
        ),
        same_organization("rfq_line_id", "rfq_lines"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("quotation_id", "rfq_line_id"),
        CheckConstraint("unit_price >= 0", name="price_never_negative"),
    )


class SupplierSelection(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Which quotation was selected, by whom, and why: one for each request for quotation. When
    another is selected in its place, the audit trail keeps the first."""

    __tablename__ = "supplier_selections"
    __audit__ = AuditPolicy("procurement.supplier_selection")

    rfq_id: Mapped[uuid.UUID]
    quotation_id: Mapped[uuid.UUID]
    selected_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    selected_at: Mapped[datetime]
    reason: Mapped[str] = mapped_column(String(SELECTION_REASON_MAX_LENGTH))

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "rfq_id", "quotation_id"],
            [
                "supplier_quotations.organization_id",
                "supplier_quotations.rfq_id",
                "supplier_quotations.id",
            ],
            name="fk_supplier_selections_quotation",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("rfq_id"),
        CheckConstraint("reason <> ''", name="says_why"),
    )
