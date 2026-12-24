"""What was added to the worth of stock after it came in, such as customs and freight (D-171). Like
the moves, it is only ever added to: PostgreSQL refuses to change or delete a row."""

import uuid
from decimal import Decimal

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.models.stock import AMOUNT, QUANTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import same_organization
from app.shared.models.tenant import TenantMixin


class StockRevaluation(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One product's cost going up, or down again when it was a mistake. No quantity moves."""

    __tablename__ = "stock_revaluations"
    __audit__ = AuditPolicy(
        "inventory.stock_revaluation", redacted=frozenset({"value", "variance"})
    )

    product_id: Mapped[uuid.UUID]
    # How much of it was still in stock to carry the cost.
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    # What the stock is worth more, or less where it is below zero.
    value: Mapped[Decimal] = mapped_column(AMOUNT)
    # The rest of the cost: of what had left the stock already.
    variance: Mapped[Decimal] = mapped_column(AMOUNT)
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    source_type: Mapped[str] = mapped_column(String(100))
    source_id: Mapped[uuid.UUID]
    # The one it takes back.
    reverses_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("product_id", "products"),
        same_organization("reverses_id", "stock_revaluations"),
        UniqueConstraint("organization_id", "id"),
        # Taken back once.
        UniqueConstraint("organization_id", "reverses_id"),
        Index(None, "organization_id", "product_id"),
        Index(None, "organization_id", "source_id"),
        CheckConstraint("quantity >= 0", name="quantity_never_negative"),
        CheckConstraint("quantity > 0 OR value = 0", name="nothing_carries_nothing"),
        CheckConstraint(
            "CASE WHEN reverses_id IS NULL THEN value >= 0 AND variance >= 0 ELSE value <= 0 END",
            name="goes_up_unless_taken_back",
        ),
    )
