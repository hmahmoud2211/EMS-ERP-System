"""Purchase orders: what is ordered from a supplier, for the lines of an approved purchase
request (DATABASE_SCHEMA §19, BUSINESS_WORKFLOWS B6, D-169). Their amounts are Confidential
(SECURITY §7)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import PurchaseOrderStatus
from app.modules.procurement.models.prices import AMOUNT, QUANTITY
from app.modules.procurement.models.requests import CANCEL_REASON_MAX_LENGTH
from app.modules.procurement.models.suppliers import DAYS_RANGE
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of an order, for its number, its approval, its search results, and its documents.
PURCHASE_ORDER: Final = "procurement.purchase_order"
ORDER_NOTES_MAX_LENGTH: Final = 4000
_WITH_SUPPLIER: Final = "'sent', 'partially_received', 'received', 'billed', 'closed'"
_SETTLED: Final = f"'approved', {_WITH_SUPPLIER}"


class PurchaseOrder(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Amounts are before tax. Once approved, what it orders and for how much changes only as a
    further revision, which is approved anew."""

    __tablename__ = "purchase_orders"
    __audit__ = AuditPolicy(
        PURCHASE_ORDER,
        redacted=frozenset({"delivery_cost", "lines_total", "total", "committed_total"}),
    )

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    title: Mapped[str] = mapped_column(String(200), sort_order=-80)
    supplier_id: Mapped[uuid.UUID]
    contact_id: Mapped[uuid.UUID | None]
    purchase_request_id: Mapped[uuid.UUID]
    # The selected one that it was made from, if any.
    quotation_id: Mapped[uuid.UUID | None]
    made_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # Where it is delivered, and how.
    warehouse_id: Mapped[uuid.UUID | None]
    delivery_address: Mapped[str | None] = mapped_column(String(300))
    delivery_terms: Mapped[str | None] = mapped_column(String(100))
    shipping_method: Mapped[str | None] = mapped_column(String(100))
    tracking_reference: Mapped[str | None] = mapped_column(String(100))
    expected_on: Mapped[date | None]
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    delivery_cost: Mapped[Decimal] = mapped_column(AMOUNT, server_default="0")
    lines_total: Mapped[Decimal] = mapped_column(AMOUNT)
    total: Mapped[Decimal] = mapped_column(AMOUNT)
    payment_terms_days: Mapped[int | None] = mapped_column(SmallInteger)
    payment_terms_note: Mapped[str | None] = mapped_column(String(300))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default=PurchaseOrderStatus.DRAFT.value)
    revision_no: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    submitted_at: Mapped[datetime | None]
    approved_at: Mapped[datetime | None]
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    sent_at: Mapped[datetime | None]
    # What the last approved revision came to. It holds while a further one is prepared, since the
    # supplier still has that one, and until the order is cancelled. What is
    # received isn't committed any more (D-170).
    committed_total: Mapped[Decimal | None] = mapped_column(AMOUNT)
    # Though not all of it came, and why.
    closed_at: Mapped[datetime | None]
    close_reason: Mapped[str | None] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("supplier_id", "suppliers"),
        same_organization("purchase_request_id", "purchase_requests"),
        same_organization("warehouse_id", "warehouses"),
        # The contact and the quotation are the supplier's.
        ForeignKeyConstraint(
            ["organization_id", "supplier_id", "contact_id"],
            [
                "supplier_contacts.organization_id",
                "supplier_contacts.supplier_id",
                "supplier_contacts.id",
            ],
            name="fk_purchase_orders_contact",
        ),
        ForeignKeyConstraint(
            ["organization_id", "supplier_id", "quotation_id"],
            [
                "supplier_quotations.organization_id",
                "supplier_quotations.supplier_id",
                "supplier_quotations.id",
            ],
            name="fk_purchase_orders_quotation",
        ),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "status"),
        Index(None, "organization_id", "supplier_id"),
        Index(None, "organization_id", "purchase_request_id"),
        search_index(),
        enum_check("status", PurchaseOrderStatus),
        # SoD-05, beside the approval engine.
        CheckConstraint("approved_by_id <> made_by_id", name="approved_by_another"),
        CheckConstraint(
            "(approved_at IS NULL) = (approved_by_id IS NULL)"
            f" AND (status NOT IN ({_SETTLED}) OR approved_at IS NOT NULL)"
            f" AND (status IN ({_SETTLED}, 'cancelled') OR approved_at IS NULL)",
            name="approved_by_somebody",
        ),
        CheckConstraint(
            f"(status NOT IN ({_WITH_SUPPLIER}) OR sent_at IS NOT NULL)"
            f" AND (status IN ({_WITH_SUPPLIER}, 'cancelled') OR sent_at IS NULL)",
            name="sent_has_time",
        ),
        CheckConstraint(
            "(status NOT IN ('approved', 'sent')"
            " OR (committed_total IS NOT NULL AND committed_total = total))"
            " AND (status <> 'partially_received'"
            " OR (committed_total IS NOT NULL AND committed_total BETWEEN 0 AND total))"
            " AND (status NOT IN ('received', 'billed', 'closed', 'cancelled')"
            " OR committed_total IS NULL)",
            name="commits_what_was_approved",
        ),
        CheckConstraint(
            "(status = 'closed') = (closed_at IS NOT NULL)"
            " AND (closed_at IS NULL) = (close_reason IS NULL)",
            name="closed_has_a_reason",
        ),
        CheckConstraint(
            "(status = 'cancelled') = (cancelled_at IS NOT NULL)"
            " AND (cancelled_at IS NULL) = (cancel_reason IS NULL)",
            name="cancelled_has_a_reason",
        ),
        CheckConstraint("delivery_cost >= 0 AND lines_total >= 0", name="never_negative"),
        CheckConstraint("total = lines_total + delivery_cost", name="total_adds_up"),
        CheckConstraint("revision_no > 0", name="revision_positive"),
        between("payment_terms_days", DAYS_RANGE),
        CheckConstraint(f"char_length(notes) <= {ORDER_NOTES_MAX_LENGTH}", name="notes_length"),
    )


class PurchaseOrderLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """How much of a line of the purchase request is ordered, for what price, and how much came."""

    __tablename__ = "purchase_order_lines"
    __audit__ = AuditPolicy("procurement.purchase_order_line", redacted=frozenset({"unit_price"}))

    purchase_order_id: Mapped[uuid.UUID]
    purchase_request_line_id: Mapped[uuid.UUID]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    unit_price: Mapped[Decimal] = mapped_column(AMOUNT)
    # What came and didn't go back: the sum of its receipts less their returns.
    received_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    # Where it isn't the order's day.
    expected_on: Mapped[date | None]
    note: Mapped[str | None] = mapped_column(String(500))

    __table_args__ = (
        same_organization(
            *("purchase_order_id", "purchase_orders", "CASCADE"),
            name="fk_purchase_order_lines_order",
        ),
        same_organization(
            "purchase_request_line_id",
            "purchase_request_lines",
            name="fk_purchase_order_lines_request_line",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("purchase_order_id", "purchase_request_line_id"),
        Index(None, "organization_id", "purchase_request_line_id"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("received_quantity BETWEEN 0 AND quantity", name="received_was_ordered"),
        CheckConstraint("unit_price >= 0", name="price_never_negative"),
    )


class PurchaseOrderRevision(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """An order as it was before it was changed, and why it was. Added to, never changed."""

    __tablename__ = "purchase_order_revisions"
    __audit__ = AuditPolicy(
        "procurement.purchase_order_revision", redacted=frozenset({"total", "lines"})
    )

    purchase_order_id: Mapped[uuid.UUID]
    revision_no: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(20))
    total: Mapped[Decimal] = mapped_column(AMOUNT)
    # Each line's request line, quantity, and price, as text.
    lines: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    reason: Mapped[str] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    changed_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        same_organization(
            *("purchase_order_id", "purchase_orders", "CASCADE"),
            name="fk_purchase_order_revisions_order",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("purchase_order_id", "revision_no"),
        CheckConstraint("status IN ('approved', 'sent', 'rejected')", name="status"),
    )
