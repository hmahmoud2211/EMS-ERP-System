"""Goods that came for a purchase order, their inspection, and what went back to the supplier
(DATABASE_SCHEMA §19, BUSINESS_WORKFLOWS B7 and B8, D-170). None of them changes afterwards, but for
the running totals of a receipt's lines. What was in stock moved with the same transaction."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import ReturnReason
from app.modules.procurement.models.prices import AMOUNT, QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import (
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity types, for their numbers, search results, documents, and stock operations.
GOODS_RECEIPT: Final = "procurement.goods_receipt"
PURCHASE_RETURN: Final = "procurement.purchase_return"
RECEIPT_NOTE_MAX_LENGTH: Final = 500


class GoodsReceipt(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One delivery, whole or part of an order. A mistake is put right by a return."""

    __tablename__ = "goods_receipts"
    __audit__ = AuditPolicy(GOODS_RECEIPT)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    purchase_order_id: Mapped[uuid.UUID]
    # Null when nothing of it is kept in stock, and nobody said where it came.
    warehouse_id: Mapped[uuid.UUID | None]
    received_on: Mapped[date]
    received_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # The supplier's own number of it.
    delivery_note: Mapped[str | None] = mapped_column(String(100))
    note: Mapped[str | None] = mapped_column(String(RECEIPT_NOTE_MAX_LENGTH))
    # What one of the order's currency was worth in the base currency that day.
    exchange_rate: Mapped[Decimal] = mapped_column(Numeric(18, 8))
    # The stock's operation with its moves, if anything of it is kept in stock.
    stock_operation_id: Mapped[uuid.UUID | None]
    search_text: Mapped[str] = search_column("number", "delivery_note")

    __table_args__ = (
        same_organization("purchase_order_id", "purchase_orders"),
        same_organization("warehouse_id", "warehouses"),
        same_organization("stock_operation_id", "stock_operations"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "stock_operation_id"),
        Index(None, "organization_id", "purchase_order_id"),
        Index(None, "organization_id", "warehouse_id"),
        Index(None, "organization_id", "received_on"),
        search_index(),
        CheckConstraint("exchange_rate > 0", name="rate_positive"),
        CheckConstraint(
            "stock_operation_id IS NULL OR warehouse_id IS NOT NULL", name="stock_is_somewhere"
        ),
    )


class GoodsReceiptLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Some of one line of the order: another lot, or another bin, is another line."""

    __tablename__ = "goods_receipt_lines"
    __audit__ = AuditPolicy("procurement.goods_receipt_line", redacted=frozenset({"unit_cost"}))

    goods_receipt_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    purchase_order_line_id: Mapped[uuid.UUID]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # The bin it went to. Null for what isn't kept in stock.
    location_id: Mapped[uuid.UUID | None]
    lot_number: Mapped[str | None] = mapped_column(String(100))
    serial_numbers: Mapped[list[str]] = mapped_column(JSONB, server_default="[]")
    # The order's price in the base currency, at that day's rate. Landed costs aren't in it.
    unit_cost: Mapped[Decimal] = mapped_column(AMOUNT)
    accepted_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    rejected_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    returned_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")

    __table_args__ = (
        same_organization("goods_receipt_id", "goods_receipts"),
        same_organization(
            "purchase_order_line_id",
            "purchase_order_lines",
            name="fk_goods_receipt_lines_order_line",
        ),
        same_organization("location_id", "storage_locations"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("goods_receipt_id", "position"),
        Index(None, "organization_id", "purchase_order_line_id"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_cost >= 0", name="cost_never_negative"),
        CheckConstraint("returned_quantity BETWEEN 0 AND quantity", name="returned_came"),
        CheckConstraint(
            "accepted_quantity >= 0 AND rejected_quantity >= 0"
            " AND accepted_quantity + rejected_quantity <= quantity",
            name="inspected_came",
        ),
        CheckConstraint("rejected_quantity <= returned_quantity", name="rejected_went_back"),
    )


class QualityInspection(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """What somebody found of a delivery, or of a part of it."""

    __tablename__ = "quality_inspections"
    __audit__ = AuditPolicy("procurement.quality_inspection")

    goods_receipt_id: Mapped[uuid.UUID]
    inspected_on: Mapped[date]
    inspected_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(String(RECEIPT_NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("goods_receipt_id", "goods_receipts"),
        UniqueConstraint("organization_id", "goods_receipt_id", "id"),
        UniqueConstraint("organization_id", "id"),
    )


class QualityInspectionLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "quality_inspection_lines"
    __audit__ = AuditPolicy("procurement.quality_inspection_line")

    quality_inspection_id: Mapped[uuid.UUID]
    goods_receipt_line_id: Mapped[uuid.UUID]
    accepted_quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    rejected_quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    finding: Mapped[str | None] = mapped_column(String(RECEIPT_NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization(
            "quality_inspection_id",
            "quality_inspections",
            name="fk_quality_inspection_lines_inspection",
        ),
        same_organization(
            "goods_receipt_line_id",
            "goods_receipt_lines",
            name="fk_quality_inspection_lines_receipt_line",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint(
            *("quality_inspection_id", "goods_receipt_line_id"),
            name="uq_quality_inspection_lines_receipt_line",
        ),
        CheckConstraint(
            "accepted_quantity >= 0 AND rejected_quantity >= 0"
            " AND accepted_quantity + rejected_quantity > 0",
            name="inspects_something",
        ),
        CheckConstraint(
            "rejected_quantity = 0 OR finding IS NOT NULL", name="rejection_has_a_finding"
        ),
    )


class PurchaseReturn(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """Goods of one receipt that go back to the supplier. The order expects them again, until it is
    closed."""

    __tablename__ = "purchase_returns"
    __audit__ = AuditPolicy(PURCHASE_RETURN)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    goods_receipt_id: Mapped[uuid.UUID]
    # The inspection that rejected them.
    quality_inspection_id: Mapped[uuid.UUID | None]
    returned_on: Mapped[date]
    returned_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(RECEIPT_NOTE_MAX_LENGTH))
    # Where they were, which may be another warehouse than the one they came to.
    warehouse_id: Mapped[uuid.UUID | None]
    stock_operation_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("goods_receipt_id", "goods_receipts"),
        same_organization(
            *("quality_inspection_id", "quality_inspections"),
            name="fk_purchase_returns_inspection",
        ),
        same_organization("warehouse_id", "warehouses"),
        same_organization("stock_operation_id", "stock_operations"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "quality_inspection_id"),
        UniqueConstraint("organization_id", "stock_operation_id"),
        Index(None, "organization_id", "goods_receipt_id"),
        enum_check("reason", ReturnReason),
        CheckConstraint(
            "(quality_inspection_id IS NOT NULL) = (reason = 'rejected')",
            name="rejected_by_an_inspection",
        ),
        CheckConstraint(
            "stock_operation_id IS NULL OR warehouse_id IS NOT NULL", name="stock_is_somewhere"
        ),
    )


class PurchaseReturnLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "purchase_return_lines"
    __audit__ = AuditPolicy("procurement.purchase_return_line")

    purchase_return_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    goods_receipt_line_id: Mapped[uuid.UUID]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # The bin it left.
    location_id: Mapped[uuid.UUID | None]
    serial_numbers: Mapped[list[str]] = mapped_column(JSONB, server_default="[]")

    __table_args__ = (
        same_organization("purchase_return_id", "purchase_returns"),
        same_organization(
            *("goods_receipt_line_id", "goods_receipt_lines"),
            name="fk_purchase_return_lines_receipt_line",
        ),
        same_organization("location_id", "storage_locations"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("purchase_return_id", "position"),
        Index(None, "organization_id", "goods_receipt_line_id"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
    )
