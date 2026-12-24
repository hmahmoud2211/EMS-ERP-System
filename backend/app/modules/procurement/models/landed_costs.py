"""Freight, customs, and other charges of a supplier's invoice, spread over the goods they were paid
for (DATABASE_SCHEMA §19, D-171). What is still in stock is worth that much more."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import SpreadBasis
from app.modules.procurement.models.prices import AMOUNT
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

LANDED_COST: Final = "procurement.landed_cost"


class LandedCost(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """All the charges of one invoice, spread once. A mistake is undone, and spread anew."""

    __tablename__ = "landed_costs"
    __audit__ = AuditPolicy(LANDED_COST, redacted=frozenset({"amount"}))

    supplier_invoice_id: Mapped[uuid.UUID]
    basis: Mapped[str] = mapped_column(String(20))
    # Of the invoice's day, to the base currency that the amounts are in.
    exchange_rate: Mapped[Decimal] = mapped_column(Numeric(18, 8))
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    spread_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    undone_at: Mapped[datetime | None]
    undone_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        same_organization("supplier_invoice_id", "supplier_invoices"),
        UniqueConstraint("organization_id", "id"),
        Index(
            "uq_landed_costs_spread_once",
            *("organization_id", "supplier_invoice_id"),
            unique=True,
            postgresql_where=text("undone_at IS NULL"),
        ),
        enum_check("basis", SpreadBasis),
        CheckConstraint("exchange_rate > 0", name="rate_positive"),
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("(undone_at IS NULL) = (undone_by_id IS NULL)", name="undone_by_somebody"),
    )


class LandedCostLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "landed_cost_lines"
    __audit__ = AuditPolicy(
        "procurement.landed_cost_line", redacted=frozenset({"amount", "stock_value"})
    )

    landed_cost_id: Mapped[uuid.UUID]
    goods_receipt_line_id: Mapped[uuid.UUID]
    amount: Mapped[Decimal] = mapped_column(AMOUNT)
    # How much of it went into what the stock is worth. The rest is of goods that had left it, or
    # that never are in stock.
    stock_value: Mapped[Decimal] = mapped_column(AMOUNT)

    __table_args__ = (
        same_organization("landed_cost_id", "landed_costs"),
        same_organization("goods_receipt_line_id", "goods_receipt_lines"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("landed_cost_id", "goods_receipt_line_id"),
        Index(None, "organization_id", "goods_receipt_line_id"),
        CheckConstraint("stock_value BETWEEN 0 AND amount", name="stock_has_a_part"),
    )
