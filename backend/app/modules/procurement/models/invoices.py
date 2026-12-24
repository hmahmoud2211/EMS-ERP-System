"""What suppliers bill, entered once and matched against the order and what came (DATABASE_SCHEMA
§19, BUSINESS_WORKFLOWS B9, D-171). The amounts are Confidential (SECURITY §7)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Computed,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import ChargeKind, SupplierInvoiceStatus
from app.modules.procurement.models.prices import AMOUNT, QUANTITY
from app.modules.procurement.models.requests import CANCEL_REASON_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.second_person import DECISION_NOTE_MAX_LENGTH
from app.shared.models.tenant import TenantMixin

SUPPLIER_INVOICE: Final = "procurement.supplier_invoice"
INVOICE_NOTE_MAX_LENGTH: Final = 500


class SupplierInvoice(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """As the supplier's paper says. A mistake is cancelled, and entered anew."""

    __tablename__ = "supplier_invoices"
    __audit__ = AuditPolicy(
        SUPPLIER_INVOICE,
        redacted=frozenset({"lines_total", "tax_total", "rounding", "total", "problems"}),
    )

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    supplier_id: Mapped[uuid.UUID]
    # The supplier's own number of it, and how two spellings of one are told to be the same.
    supplier_invoice_no: Mapped[str] = mapped_column(String(100))
    number_key: Mapped[str] = mapped_column(
        Text,
        Computed("replace(normalize_search(supplier_invoice_no), ' ', '')", persisted=True),
        deferred=True,
    )
    # Null for one that bills only charges, such as a customs broker's.
    purchase_order_id: Mapped[uuid.UUID | None]
    invoice_date: Mapped[date]
    due_date: Mapped[date | None]
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # Of the goods and the charges, before tax.
    lines_total: Mapped[Decimal] = mapped_column(AMOUNT)
    # As the paper says: no rate is known or worked out here.
    tax_total: Mapped[Decimal] = mapped_column(AMOUNT)
    # What the paper's own rounding of its lines makes of the total.
    rounding: Mapped[Decimal] = mapped_column(AMOUNT)
    total: Mapped[Decimal] = mapped_column(AMOUNT)
    note: Mapped[str | None] = mapped_column(String(INVOICE_NOTE_MAX_LENGTH))
    status: Mapped[str] = mapped_column(String(20))
    # What didn't match when it was last compared (`services/matching`).
    problems: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, server_default="[]")
    entered_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # On an exception, by somebody who had no part in it or in its order (SoD-05).
    decided_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None]
    decision_note: Mapped[str | None] = mapped_column(String(DECISION_NOTE_MAX_LENGTH))
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number", "supplier_invoice_no")

    __table_args__ = (
        same_organization("supplier_id", "suppliers"),
        same_organization("purchase_order_id", "purchase_orders"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        # Entered once. One entered by mistake is cancelled first.
        Index(
            "uq_supplier_invoices_supplier_number",
            *("organization_id", "supplier_id", "number_key"),
            unique=True,
            postgresql_where=text("status <> 'cancelled'"),
        ),
        Index(None, "organization_id", "purchase_order_id"),
        Index(None, "organization_id", "status"),
        Index(None, "organization_id", "invoice_date"),
        search_index(),
        enum_check("status", SupplierInvoiceStatus),
        CheckConstraint("number_key <> ''", name="number_says_something"),
        CheckConstraint("decided_by_id <> entered_by_id", name="decided_by_another"),
        CheckConstraint(
            "(decided_by_id IS NULL) = (decided_at IS NULL)"
            " AND (status NOT IN ('approved', 'rejected') OR decided_by_id IS NOT NULL)"
            " AND (status NOT IN ('matched', 'exception') OR decided_by_id IS NULL)",
            name="decided_by_somebody",
        ),
        CheckConstraint(
            "(status <> 'exception' OR problems <> '[]') AND (status <> 'matched'"
            " OR problems = '[]')",
            name="exception_has_problems",
        ),
        CheckConstraint(
            "(status = 'cancelled') = (cancelled_at IS NOT NULL)"
            " AND (cancelled_at IS NULL) = (cancel_reason IS NULL)",
            name="cancelled_has_a_reason",
        ),
        CheckConstraint(
            "lines_total >= 0 AND tax_total >= 0 AND total >= 0", name="never_negative"
        ),
        CheckConstraint("total = lines_total + tax_total + rounding", name="total_adds_up"),
        CheckConstraint("due_date >= invoice_date", name="due_after_its_date"),
    )


class SupplierInvoiceLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Goods of one line of the order, or a charge such as freight or customs."""

    __tablename__ = "supplier_invoice_lines"
    __audit__ = AuditPolicy(
        "procurement.supplier_invoice_line", redacted=frozenset({"unit_price", "amount"})
    )

    supplier_invoice_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    purchase_order_line_id: Mapped[uuid.UUID | None]
    quantity: Mapped[Decimal | None] = mapped_column(QUANTITY)
    unit_price: Mapped[Decimal | None] = mapped_column(AMOUNT)
    charge_kind: Mapped[str | None] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(String(INVOICE_NOTE_MAX_LENGTH))
    # Before tax.
    amount: Mapped[Decimal] = mapped_column(AMOUNT)

    __table_args__ = (
        same_organization("supplier_invoice_id", "supplier_invoices"),
        same_organization(
            *("purchase_order_line_id", "purchase_order_lines"),
            name="fk_supplier_invoice_lines_order_line",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("supplier_invoice_id", "position"),
        Index("ix_supplier_invoice_lines_order_line", "organization_id", "purchase_order_line_id"),
        enum_check("charge_kind", ChargeKind),
        CheckConstraint(
            "num_nonnulls(purchase_order_line_id, charge_kind) = 1"
            " AND (purchase_order_line_id IS NULL) = (quantity IS NULL)"
            " AND (purchase_order_line_id IS NULL) = (unit_price IS NULL)",
            name="goods_or_a_charge",
        ),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0 AND amount >= 0", name="never_negative"),
    )


class ProcurementSettings(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """How far an invoice may differ and still match. One row for an organization, once it has
    chosen: until then nothing may differ."""

    __tablename__ = "procurement_settings"
    __audit__ = AuditPolicy("procurement.settings")

    quantity_tolerance_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), server_default="0")
    price_tolerance_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), server_default="0")

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(
            "quantity_tolerance_percent BETWEEN 0 AND 100"
            " AND price_tolerance_percent BETWEEN 0 AND 100",
            name="percents_in_range",
        ),
    )
