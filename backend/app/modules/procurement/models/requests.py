"""Purchase requests and what they ask for (DATABASE_SCHEMA §19, BUSINESS_WORKFLOWS B1 to B3,
D-167)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import BudgetCheck, PurchaseRequestStatus
from app.modules.procurement.models.prices import AMOUNT, QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization, search_column, search_index
from app.shared.models.tenant import TenantMixin

# The entity type of a request, for its number, its approval, its search results, and its documents.
PURCHASE_REQUEST: Final = "procurement.purchase_request"
REASON_MAX_LENGTH: Final = 4000
CANCEL_REASON_MAX_LENGTH: Final = 500


class PurchaseRequest(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Somebody asks for something to be purchased, for a department, a warehouse, or a record of
    another module. Its lines and texts change until it goes for approval, or once it came back."""

    __tablename__ = "purchase_requests"
    __audit__ = AuditPolicy(PURCHASE_REQUEST)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    title: Mapped[str] = mapped_column(String(200), sort_order=-80)
    reason: Mapped[str | None] = mapped_column(Text)
    requested_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # What it is for: one of the three, and it never changes.
    department_id: Mapped[uuid.UUID | None]
    warehouse_id: Mapped[uuid.UUID | None]
    # Such as `projects.project`: a type that its module registered (`registry.purchase_sources`).
    source_type: Mapped[str | None] = mapped_column(String(100))
    source_id: Mapped[uuid.UUID | None]
    needed_by: Mapped[date | None]
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # What its lines come to. None while one of them has no price: its approval then can't be
    # decided by the amount.
    estimated_total: Mapped[Decimal | None] = mapped_column(AMOUNT)
    status: Mapped[str] = mapped_column(
        String(20), server_default=PurchaseRequestStatus.DRAFT.value
    )
    submitted_at: Mapped[datetime | None]
    # What the budget said when it was sent.
    budget_check: Mapped[str | None] = mapped_column(String(20))
    approved_at: Mapped[datetime | None]
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("department_id", "departments"),
        same_organization("warehouse_id", "warehouses"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "status"),
        Index(None, "organization_id", "requested_by_id"),
        Index(None, "organization_id", "source_id"),
        search_index(),
        enum_check("status", PurchaseRequestStatus),
        enum_check("budget_check", BudgetCheck),
        CheckConstraint(
            "num_nonnulls(department_id, warehouse_id, source_id) = 1", name="for_one_thing"
        ),
        CheckConstraint("(source_type IS NULL) = (source_id IS NULL)", name="source_whole"),
        CheckConstraint("estimated_total >= 0", name="total_never_negative"),
        CheckConstraint(
            "(status = 'draft') = (submitted_at IS NULL)"
            " AND (submitted_at IS NULL) = (budget_check IS NULL)",
            name="sent_with_a_budget_check",
        ),
        CheckConstraint(
            "(status IN ('approved', 'cancelled')) = (approved_at IS NOT NULL)",
            name="approved_has_time",
        ),
        CheckConstraint(
            "(status = 'cancelled') = (cancelled_at IS NOT NULL)"
            " AND (cancelled_at IS NULL) = (cancel_reason IS NULL)",
            name="cancelled_has_a_reason",
        ),
        CheckConstraint(f"char_length(reason) <= {REASON_MAX_LENGTH}", name="reason_length"),
    )


class PurchaseRequestLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """A product of the catalogue, or something described that isn't in it."""

    __tablename__ = "purchase_request_lines"
    __audit__ = AuditPolicy("procurement.purchase_request_line")

    purchase_request_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    product_id: Mapped[uuid.UUID | None]
    description: Mapped[str | None] = mapped_column(String(500))
    # A product's own, as it was when it was asked for.
    unit_id: Mapped[uuid.UUID]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # What the requester expects one to cost, before tax. Never a supplier's price filled in: those
    # are confidential.
    estimated_unit_price: Mapped[Decimal | None] = mapped_column(AMOUNT)
    note: Mapped[str | None] = mapped_column(String(500))

    __table_args__ = (
        same_organization(
            *("purchase_request_id", "purchase_requests", "CASCADE"),
            name="fk_purchase_request_lines_request",
        ),
        same_organization("product_id", "products"),
        same_organization("unit_id", "units_of_measure", name="fk_purchase_request_lines_unit"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("purchase_request_id", "position"),
        CheckConstraint("num_nonnulls(product_id, description) = 1", name="names_one_thing"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("estimated_unit_price >= 0", name="price_never_negative"),
    )
