"""What is in stock, and what it cost (DATABASE_SCHEMA §20, D-162).

`stock_quants` and `product_costs` are the running totals of the moves. Only the ledger
(`services/ledger.py`) writes them, in the transaction that writes the move.
"""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.enums import SerialStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

QUANTITY = Numeric(18, 4)
AMOUNT = Numeric(19, 4)


class Lot(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """A batch a product was made in. A receipt names it for the first time."""

    __tablename__ = "lots"
    __audit__ = AuditPolicy("inventory.lot")

    product_id: Mapped[uuid.UUID]
    number: Mapped[str] = mapped_column(String(100))
    expires_on: Mapped[date | None]

    __table_args__ = (
        same_organization("product_id", "products"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "product_id", "number"),
    )


class SerialNumber(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One item, for its whole life. A receipt names it for the first time."""

    __tablename__ = "serial_numbers"
    __audit__ = AuditPolicy("inventory.serial_number")

    product_id: Mapped[uuid.UUID]
    number: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20))

    __table_args__ = (
        same_organization("product_id", "products"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "product_id", "number"),
        enum_check("status", SerialStatus),
    )


class StockQuant(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """How much of a product is in a bin, by lot and by serial number where it has them."""

    __tablename__ = "stock_quants"

    product_id: Mapped[uuid.UUID]
    location_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID | None]
    serial_id: Mapped[uuid.UUID | None]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # Of the active reservations. Nothing else takes it.
    reserved_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    # How far below zero an approved exception lets it go.
    negative_limit: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")

    __table_args__ = (
        same_organization("product_id", "products"),
        same_organization("location_id", "storage_locations"),
        same_organization("lot_id", "lots"),
        same_organization("serial_id", "serial_numbers"),
        UniqueConstraint("organization_id", "id"),
        # Named here: the convention's name is longer than PostgreSQL allows.
        UniqueConstraint(
            *("organization_id", "product_id", "location_id", "lot_id", "serial_id"),
            name="uq_stock_quants_place",
            postgresql_nulls_not_distinct=True,
        ),
        # One item is in one place.
        Index(
            "uq_stock_quants_serial_in_one_place",
            "serial_id",
            unique=True,
            postgresql_where=text("quantity > 0"),
        ),
        Index(None, "organization_id", "location_id"),
        CheckConstraint("negative_limit >= 0", name="limit_not_negative"),
        CheckConstraint("quantity >= -negative_limit", name="never_negative"),
        CheckConstraint(
            "reserved_quantity >= 0 AND reserved_quantity <= greatest(quantity, 0)",
            name="reserved_is_there",
        ),
        CheckConstraint("serial_id IS NULL OR quantity IN (0, 1)", name="serial_is_one"),
    )


class ProductCost(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """The weighted average cost of a product in the whole organization (ACCOUNTING_RULES §12).

    `value` is exact, to the currency's minor units: what came in less what went out. The average
    is for new moves to use. It stays when the last item leaves.
    """

    __tablename__ = "product_costs"

    product_id: Mapped[uuid.UUID]
    quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    value: Mapped[Decimal] = mapped_column(AMOUNT, server_default="0")
    # Null until something came in.
    average_cost: Mapped[Decimal | None] = mapped_column(AMOUNT)
    # The organization's base currency, which never changes.
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))

    __table_args__ = (
        same_organization("product_id", "products"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "product_id"),
        # Below zero only while an approved exception lets a bin be (D-163).
        CheckConstraint(
            "CASE WHEN quantity > 0 THEN value >= 0 WHEN quantity < 0 THEN value <= 0"
            " ELSE value = 0 END",
            name="value_goes_with_quantity",
        ),
        CheckConstraint("average_cost >= 0", name="average_never_negative"),
    )
