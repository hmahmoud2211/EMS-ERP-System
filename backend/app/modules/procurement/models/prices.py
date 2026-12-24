"""What suppliers ask for the products of the catalogue (DATABASE_SCHEMA §19, D-166): each price for
a time, from a quantity on. Confidential (SECURITY §7)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, literal_column

from app.modules.procurement.models.suppliers import DAYS_RANGE
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, same_organization
from app.shared.models.tenant import TenantMixin

# As stock keeps them (D-162).
QUANTITY: Final = Numeric(18, 4)
AMOUNT: Final = Numeric(19, 4)


def _one_at_a_time() -> ExcludeConstraint:
    """Named in full: the naming convention has no rule for these. A range without an end goes on
    for good."""
    days = func.daterange(
        literal_column("valid_from"), literal_column("valid_until"), literal_column("'[]'")
    )
    same = ("supplier_id", "product_id", "currency_code", "min_quantity")
    return ExcludeConstraint(
        *((literal_column(column), "=") for column in same),
        (days, "&&"),
        using="gist",
        name="ex_supplier_prices_no_overlap",
    )


class SupplierPrice(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "supplier_prices"
    __audit__ = AuditPolicy("procurement.supplier_price", redacted=frozenset({"unit_price"}))

    supplier_id: Mapped[uuid.UUID]
    product_id: Mapped[uuid.UUID]
    # What the supplier calls the product.
    supplier_part_number: Mapped[str | None] = mapped_column(String(100))
    # For one of the product's unit, before tax.
    unit_price: Mapped[Decimal] = mapped_column(AMOUNT)
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # From this quantity on. Zero: whatever the quantity.
    min_quantity: Mapped[Decimal] = mapped_column(QUANTITY, server_default="0")
    # Of this product. Without it, the supplier's own.
    lead_time_days: Mapped[int | None] = mapped_column(SmallInteger)
    valid_from: Mapped[date]
    valid_until: Mapped[date | None]

    __table_args__ = (
        same_organization("supplier_id", "suppliers", ondelete="CASCADE"),
        same_organization("product_id", "products"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "supplier_id"),
        Index(None, "organization_id", "product_id"),
        CheckConstraint("unit_price >= 0", name="price_never_negative"),
        CheckConstraint("min_quantity >= 0", name="quantity_never_negative"),
        CheckConstraint("valid_until >= valid_from", name="valid_days_in_order"),
        between("lead_time_days", DAYS_RANGE),
        _one_at_a_time(),
    )
