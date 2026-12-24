"""The ledger of stock (DATABASE_SCHEMA §20, D-162). It is only ever added to: PostgreSQL refuses to
change or delete an operation or a move, and a mistake is put right by another one."""

import uuid
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.enums import MoveKind
from app.modules.inventory.models.stock import AMOUNT, QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of an operation, for its number.
STOCK_OPERATION: Final = "inventory.stock_operation"
NOTE_MAX_LENGTH: Final = 500


class StockOperation(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One receipt, issue, transfer, or return, with all its moves. It is done or it isn't."""

    __tablename__ = "stock_operations"
    __audit__ = AuditPolicy(STOCK_OPERATION)

    number: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(20))
    # Where it happened. A transfer leaves it.
    warehouse_id: Mapped[uuid.UUID]
    # Of a transfer only, and the same one when it is between two bins.
    to_warehouse_id: Mapped[uuid.UUID | None]
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    # The adjustment that was approved.
    adjustment_id: Mapped[uuid.UUID | None]
    # Another module's record that moved it, such as a goods receipt (D-170).
    source_type: Mapped[str | None] = mapped_column(String(100))
    source_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("warehouse_id", "warehouses"),
        same_organization("to_warehouse_id", "warehouses"),
        UniqueConstraint("organization_id", "id"),
        same_organization("adjustment_id", "stock_adjustments"),
        UniqueConstraint("organization_id", "number"),
        # An adjustment is carried out once.
        UniqueConstraint("organization_id", "adjustment_id"),
        Index(None, "organization_id", "created_at"),
        Index(None, "organization_id", "source_id"),
        Index(None, "organization_id", "warehouse_id"),
        Index(None, "organization_id", "to_warehouse_id"),
        enum_check("kind", MoveKind),
        CheckConstraint(
            "(to_warehouse_id IS NOT NULL) = (kind = 'transfer')", name="transfer_has_two_ends"
        ),
        CheckConstraint(
            "(adjustment_id IS NOT NULL) = (kind = 'adjustment')", name="adjustment_was_approved"
        ),
        CheckConstraint("(source_type IS NULL) = (source_id IS NULL)", name="source_whole"),
        CheckConstraint(
            "kind <> 'supplier_return' OR source_id IS NOT NULL", name="goes_back_for_something"
        ),
    )


def _location(column: str) -> ForeignKeyConstraint:
    """Named here: the convention's names are longer than PostgreSQL allows."""
    return ForeignKeyConstraint(
        ["organization_id", column],
        ["storage_locations.organization_id", "storage_locations.id"],
        name=f"fk_stock_moves_{column.removesuffix('_id')}",
    )


class StockMove(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One product, lot, or item going from one place to another."""

    __tablename__ = "stock_moves"
    __audit__ = AuditPolicy(
        "inventory.stock_move", redacted=frozenset({"unit_cost", "value", "cost_variance"})
    )

    operation_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    kind: Mapped[str] = mapped_column(String(20))
    product_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID | None]
    serial_id: Mapped[uuid.UUID | None]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    from_location_id: Mapped[uuid.UUID | None]
    to_location_id: Mapped[uuid.UUID | None]
    # The issue whose items came back.
    returned_move_id: Mapped[uuid.UUID | None]
    # Of an issue: what it was kept for.
    reservation_id: Mapped[uuid.UUID | None]
    unit_cost: Mapped[Decimal] = mapped_column(AMOUNT)
    # What the move adds to the stock's value or takes from it. A transfer changes nothing.
    value: Mapped[Decimal] = mapped_column(AMOUNT)
    # What came in covers stock that went out below zero at another cost: the difference, which
    # isn't part of what is in stock. It may be less than zero.
    cost_variance: Mapped[Decimal] = mapped_column(AMOUNT, server_default="0")
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))

    __table_args__ = (
        same_organization("operation_id", "stock_operations"),
        same_organization("product_id", "products"),
        same_organization("lot_id", "lots"),
        same_organization("serial_id", "serial_numbers"),
        same_organization("returned_move_id", "stock_moves"),
        same_organization("reservation_id", "stock_reservations"),
        _location("from_location_id"),
        _location("to_location_id"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("operation_id", "position"),
        Index(None, "organization_id", "created_at"),
        Index(None, "organization_id", "product_id", "created_at"),
        Index(None, "organization_id", "lot_id"),
        Index(None, "organization_id", "serial_id"),
        Index(None, "organization_id", "from_location_id"),
        Index(None, "organization_id", "to_location_id"),
        Index(None, "organization_id", "returned_move_id"),
        Index(None, "organization_id", "reservation_id"),
        enum_check("kind", MoveKind),
        CheckConstraint("position > 0", name="position_positive"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("serial_id IS NULL OR quantity = 1", name="serial_is_one"),
        CheckConstraint("unit_cost >= 0 AND value >= 0", name="cost_never_negative"),
        CheckConstraint(
            "kind = 'adjustment'"
            " OR (from_location_id IS NOT NULL)"
            " = (kind IN ('issue', 'transfer', 'supplier_return'))",
            name="leaves",
        ),
        CheckConstraint(
            "kind = 'adjustment'"
            " OR (to_location_id IS NOT NULL) = (kind IN ('receipt', 'transfer', 'return'))",
            name="arrives",
        ),
        CheckConstraint(
            "kind <> 'adjustment' OR num_nonnulls(from_location_id, to_location_id) = 1",
            name="adjusts_one_end",
        ),
        CheckConstraint("reservation_id IS NULL OR kind = 'issue'", name="reserved_for_an_issue"),
        CheckConstraint("cost_variance = 0 OR to_location_id IS NOT NULL", name="variance_arrives"),
        CheckConstraint("from_location_id <> to_location_id", name="goes_somewhere"),
        CheckConstraint(
            "(returned_move_id IS NOT NULL) = (kind = 'return')", name="returns_an_issue"
        ),
    )
