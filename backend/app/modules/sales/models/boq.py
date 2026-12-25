"""The bill of quantities of a revision: sections, and lines in them (DATABASE_SCHEMA §17, D-126).

A line may name a product of the catalogue, and says in its own words what the customer reads
(D-174).
"""

import uuid
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.sales.enums import LineKind
from app.modules.sales.models.quotations import MONEY, TITLE_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

SECTION: Final = "sales.quotation_section"
LINE: Final = "sales.quotation_line"

QUANTITY: Final = Numeric(18, 4)
DESCRIPTION_MAX_LENGTH: Final = 1000
UNIT_MAX_LENGTH: Final = 20


class QuotationSection(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A part of the offer, such as the control panels or the commissioning."""

    __tablename__ = "quotation_sections"
    __audit__ = AuditPolicy(SECTION)

    revision_id: Mapped[uuid.UUID]
    # From 1, in the order the customer reads them.
    position: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))

    __table_args__ = (
        same_organization("revision_id", "quotation_revisions", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        # What a line refers to, so that it stays in a section of its own revision.
        UniqueConstraint("organization_id", "revision_id", "id"),
        Index(None, "organization_id", "revision_id", "position"),
        CheckConstraint("position >= 1", name="position_positive"),
    )


class QuotationLine(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Something offered: how many, at what price, and what it costs."""

    __tablename__ = "quotation_lines"
    # The trail is read under `audit.view`, which `sales.quotations.cost_view` doesn't follow:
    # that a cost changed shows, never what it is (D-126).
    __audit__ = AuditPolicy(LINE, redacted=frozenset({"unit_cost", "cost_amount"}))

    revision_id: Mapped[uuid.UUID]
    section_id: Mapped[uuid.UUID]
    # From 1 within its section.
    position: Mapped[int] = mapped_column(SmallInteger)
    kind: Mapped[str] = mapped_column(String(20))
    # The product of the catalogue that is offered. None: described by hand.
    product_id: Mapped[uuid.UUID | None]
    description: Mapped[str] = mapped_column(String(DESCRIPTION_MAX_LENGTH))
    # As the customer counts it, such as "pcs", "m", or "lot".
    unit: Mapped[str] = mapped_column(String(UNIT_MAX_LENGTH))
    quantity: Mapped[Decimal] = mapped_column(QUANTITY)
    unit_price: Mapped[Decimal] = mapped_column(MONEY)
    # What one costs the organization: never in what the customer receives.
    unit_cost: Mapped[Decimal | None] = mapped_column(MONEY)
    # Quantity times the unit's, rounded to the currency's minor units (ACCOUNTING_RULES §9).
    amount: Mapped[Decimal] = mapped_column(MONEY)
    cost_amount: Mapped[Decimal | None] = mapped_column(MONEY)

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "revision_id", "section_id"],
            [
                "quotation_sections.organization_id",
                "quotation_sections.revision_id",
                "quotation_sections.id",
            ],
            ondelete="CASCADE",
        ),
        same_organization("product_id", "products"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "revision_id", "section_id", "position"),
        Index(None, "organization_id", "product_id"),
        enum_check("kind", LineKind),
        CheckConstraint("position >= 1", name="position_positive"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0 AND amount >= 0", name="price_not_negative"),
        CheckConstraint("unit_cost >= 0 AND cost_amount >= 0", name="cost_not_negative"),
        CheckConstraint("(unit_cost IS NULL) = (cost_amount IS NULL)", name="cost_has_amount"),
        CheckConstraint("char_length(btrim(description)) > 0", name="description_present"),
        CheckConstraint("char_length(btrim(unit)) > 0", name="unit_present"),
    )
