"""Counts of a warehouse, and the points where a product is ordered again (DATABASE_SCHEMA §20,
D-163)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.enums import CountStatus
from app.modules.inventory.models.moves import NOTE_MAX_LENGTH
from app.modules.inventory.models.stock import QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of a count, for its number.
INVENTORY_COUNT: Final = "inventory.inventory_count"


class InventoryCount(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """People go and look. What differs becomes an adjustment that somebody else approves."""

    __tablename__ = "inventory_counts"
    __audit__ = AuditPolicy(INVENTORY_COUNT)

    number: Mapped[str] = mapped_column(String(40))
    warehouse_id: Mapped[uuid.UUID]
    status: Mapped[str] = mapped_column(String(20), server_default=CountStatus.OPEN.value)
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    completed_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("warehouse_id", "warehouses"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        Index(None, "organization_id", "warehouse_id"),
        Index(
            "uq_inventory_counts_one_open",
            *("organization_id", "warehouse_id"),
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
        enum_check("status", CountStatus),
        CheckConstraint(
            "(completed_at IS NOT NULL) = (status = 'completed')", name="completed_once"
        ),
    )


class InventoryCountLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """What was seen in a bin, beside what the ledger said at that moment. What moves afterwards
    changes neither, so a warehouse goes on working while it is counted."""

    __tablename__ = "inventory_count_lines"
    __audit__ = AuditPolicy("inventory.inventory_count_line")

    count_id: Mapped[uuid.UUID]
    product_id: Mapped[uuid.UUID]
    location_id: Mapped[uuid.UUID]
    # As the label shows them: what was found may not be known yet.
    lot_number: Mapped[str | None] = mapped_column(String(100))
    serial_number: Mapped[str | None] = mapped_column(String(100))
    expected_quantity: Mapped[Decimal | None] = mapped_column(QUANTITY)
    counted_quantity: Mapped[Decimal | None] = mapped_column(QUANTITY)
    counted_at: Mapped[datetime | None]
    counted_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        same_organization("count_id", "inventory_counts"),
        same_organization("product_id", "products"),
        same_organization("location_id", "storage_locations"),
        UniqueConstraint("organization_id", "id"),
        # Named here: the convention's name is longer than PostgreSQL allows.
        UniqueConstraint(
            *("count_id", "location_id", "product_id", "lot_number", "serial_number"),
            name="uq_inventory_count_lines_place",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("counted_quantity >= 0", name="counted_not_negative"),
        CheckConstraint(
            "serial_number IS NULL OR counted_quantity IN (0, 1)", name="serial_is_one"
        ),
        CheckConstraint(
            "num_nulls(expected_quantity, counted_quantity, counted_at, counted_by_id) IN (0, 4)",
            name="counted_whole",
        ),
    )


class ReorderRule(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """How little of a product a warehouse may have before more of it is ordered."""

    __tablename__ = "reorder_rules"
    __audit__ = AuditPolicy("inventory.reorder_rule")

    product_id: Mapped[uuid.UUID]
    warehouse_id: Mapped[uuid.UUID]
    # Never to be without this much.
    minimum_quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # Order at this much, while there is still time.
    reorder_point: Mapped[Decimal] = mapped_column(QUANTITY)
    # How much to order.
    reorder_quantity: Mapped[Decimal | None] = mapped_column(QUANTITY)

    __table_args__ = (
        same_organization("product_id", "products"),
        same_organization("warehouse_id", "warehouses"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "product_id", "warehouse_id"),
        CheckConstraint("minimum_quantity >= 0", name="minimum_not_negative"),
        CheckConstraint("reorder_point >= minimum_quantity", name="point_above_minimum"),
        CheckConstraint("reorder_quantity > 0", name="quantity_positive"),
    )
