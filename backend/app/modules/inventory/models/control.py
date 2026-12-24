"""Stock kept for something, and stock put right (DATABASE_SCHEMA §20, D-163)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.modules.inventory.enums import AdjustmentReason, ReservationStatus, StockRequestStatus
from app.modules.inventory.models.moves import NOTE_MAX_LENGTH
from app.modules.inventory.models.stock import AMOUNT, QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of an adjustment, for its number.
STOCK_ADJUSTMENT: Final = "inventory.stock_adjustment"


def _location_link(name: str) -> ForeignKeyConstraint:
    """Named here: the convention's names are longer than PostgreSQL allows."""
    return ForeignKeyConstraint(
        ["organization_id", "location_id"],
        ["storage_locations.organization_id", "storage_locations.id"],
        name=name,
    )


class StockReservation(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Some of what is in one bin, kept for a record of another module or for what a note says."""

    __tablename__ = "stock_reservations"
    __audit__ = AuditPolicy("inventory.stock_reservation")

    product_id: Mapped[uuid.UUID]
    location_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID | None]
    serial_id: Mapped[uuid.UUID | None]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    issued_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    status: Mapped[str] = mapped_column(String(20), server_default=ReservationStatus.ACTIVE.value)
    # Such as `projects.project`: a type that its module registered (`registry.stock_sources`).
    source_type: Mapped[str | None] = mapped_column(String(100))
    source_id: Mapped[uuid.UUID | None]
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("product_id", "products"),
        _location_link("fk_stock_reservations_location"),
        same_organization("lot_id", "lots"),
        same_organization("serial_id", "serial_numbers"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "location_id"),
        Index(None, "organization_id", "product_id"),
        Index(None, "organization_id", "source_type", "source_id"),
        enum_check("status", ReservationStatus),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(
            "issued_quantity >= 0 AND issued_quantity <= quantity", name="issued_is_reserved"
        ),
        CheckConstraint(
            "(status = 'consumed') = (issued_quantity = quantity)", name="consumed_when_issued"
        ),
        CheckConstraint("(source_type IS NULL) = (source_id IS NULL)", name="source_is_whole"),
        CheckConstraint("source_id IS NOT NULL OR note IS NOT NULL", name="kept_for_something"),
    )


class DecidedMixin:
    """Asked for by one person, and decided on by another: the database holds them apart too."""

    status: Mapped[str] = mapped_column(String(20), server_default=StockRequestStatus.PENDING.value)
    decided_at: Mapped[datetime | None]
    decision_note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))

    @declared_attr
    def requested_by_id(cls) -> Mapped[uuid.UUID]:  # noqa: N805  # SQLAlchemy passes the class.
        return mapped_column(ForeignKey("users.id"))

    @declared_attr
    def decided_by_id(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805
        return mapped_column(ForeignKey("users.id"))


def decision_rules() -> tuple[CheckConstraint, ...]:
    return (
        enum_check("status", StockRequestStatus),
        CheckConstraint("decided_by_id <> requested_by_id", name="decided_by_another"),
        CheckConstraint(
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected', 'closed'))"
            " AND (decided_by_id IS NULL) = (decided_at IS NULL)",
            name="decided_by_somebody",
        ),
    )


class StockAdjustment(
    UuidPrimaryKeyMixin,
    TenantMixin,
    DecidedMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    """What the ledger should have said. Approved, it is carried out by one operation."""

    __tablename__ = "stock_adjustments"
    __audit__ = AuditPolicy(STOCK_ADJUSTMENT)

    number: Mapped[str] = mapped_column(String(40))
    warehouse_id: Mapped[uuid.UUID]
    reason: Mapped[str] = mapped_column(String(20))
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    count_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("warehouse_id", "warehouses"),
        same_organization("count_id", "inventory_counts"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "count_id"),
        Index(None, "organization_id", "warehouse_id"),
        enum_check("reason", AdjustmentReason),
        CheckConstraint("(count_id IS NOT NULL) = (reason = 'count')", name="reason_of_a_count"),
        CheckConstraint("status <> 'closed'", name="never_closed"),
        *decision_rules(),
    )


class StockAdjustmentLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """More or less of something in a bin. The lot and the serial number are as the label shows
    them: what was found may not be known yet."""

    __tablename__ = "stock_adjustment_lines"
    __audit__ = AuditPolicy("inventory.stock_adjustment_line", redacted=frozenset({"unit_cost"}))

    adjustment_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    product_id: Mapped[uuid.UUID]
    location_id: Mapped[uuid.UUID]
    lot_number: Mapped[str | None] = mapped_column(String(100))
    serial_number: Mapped[str | None] = mapped_column(String(100))
    # Found with a plus, missing with a minus.
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # Of what was found. Without it, the average when it is approved.
    unit_cost: Mapped[Decimal | None] = mapped_column(AMOUNT)

    __table_args__ = (
        same_organization("adjustment_id", "stock_adjustments"),
        same_organization("product_id", "products"),
        _location_link("fk_stock_adjustment_lines_location"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("adjustment_id", "position"),
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        CheckConstraint("serial_number IS NULL OR abs(quantity) = 1", name="serial_is_one"),
        CheckConstraint("unit_cost >= 0", name="cost_never_negative"),
        CheckConstraint("unit_cost IS NULL OR quantity > 0", name="cost_of_what_was_found"),
    )


class NegativeStockException(
    UuidPrimaryKeyMixin,
    TenantMixin,
    DecidedMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    """How far below zero issues may take a product in one bin, from its approval until it is
    closed. Never of an item with a serial number."""

    __tablename__ = "negative_stock_exceptions"
    __audit__ = AuditPolicy("inventory.negative_stock_exception")

    product_id: Mapped[uuid.UUID]
    location_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID | None]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    reason: Mapped[str] = mapped_column(String(NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("product_id", "products"),
        _location_link("fk_negative_stock_exceptions_location"),
        same_organization("lot_id", "lots"),
        UniqueConstraint("organization_id", "id"),
        # One at a time for a place.
        Index(
            "uq_negative_stock_exceptions_open",
            *("organization_id", "product_id", "location_id", "lot_id"),
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=text("status IN ('pending', 'approved')"),
        ),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        *decision_rules(),
    )
