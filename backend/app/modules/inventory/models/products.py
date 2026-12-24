"""What the organization buys, keeps, installs, and quotes (DATABASE_SCHEMA §20, D-161)."""

import uuid
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of a product, for its number, its search results, and its documents.
PRODUCT: Final = "inventory.product"
DESCRIPTION_MAX_LENGTH: Final = 4000


class Product(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "products"
    __audit__ = AuditPolicy(PRODUCT)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    kind: Mapped[str] = mapped_column(String(20), sort_order=-84)
    name_en: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    name_ar: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    category_id: Mapped[uuid.UUID]
    unit_id: Mapped[uuid.UUID]
    manufacturer_id: Mapped[uuid.UUID | None]
    brand: Mapped[str | None] = mapped_column(String(100))
    model_number: Mapped[str | None] = mapped_column(String(100))
    # The manufacturer's own number for it.
    part_number: Mapped[str | None] = mapped_column(String(100))
    # What the scanner reads: a barcode or a QR code, exactly as it is.
    barcode: Mapped[str | None] = mapped_column(String(200))
    tracking: Mapped[str] = mapped_column(String(10), server_default=Tracking.NONE.value)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )
    search_text: Mapped[str] = search_column(
        "number", "name_en", "name_ar", "brand", "model_number", "part_number", "barcode"
    )

    __table_args__ = (
        same_organization("category_id", "product_categories"),
        same_organization("unit_id", "units_of_measure"),
        same_organization("manufacturer_id", "manufacturers"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "barcode"),
        # Entered once: a manufacturer gives a part number to one thing.
        UniqueConstraint("organization_id", "manufacturer_id", "part_number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "category_id"),
        Index(None, "organization_id", "unit_id"),
        search_index(),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("kind", ProductKind),
        enum_check("tracking", Tracking),
        enum_check("status", RecordStatus),
        CheckConstraint("kind <> 'service' OR tracking = 'none'", name="service_is_not_tracked"),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
    )


class ProductSpecification(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """One thing to know about a product, such as its range: a text, a number, or yes or no."""

    __tablename__ = "product_specifications"
    __audit__ = AuditPolicy("inventory.product_specification")

    product_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    label_en: Mapped[str | None] = mapped_column(String(100))
    label_ar: Mapped[str | None] = mapped_column(String(100))
    text_value: Mapped[str | None] = mapped_column(String(300))
    number_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    yes_no_value: Mapped[bool | None]
    # Of a number, such as "bar" or "mm". It isn't what the product is counted in.
    number_unit: Mapped[str | None] = mapped_column(String(20))

    __table_args__ = (
        same_organization("product_id", "products", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("product_id", "position"),
        any_present("label_present", "label_en", "label_ar"),
        CheckConstraint(
            "num_nonnulls(text_value, number_value, yes_no_value) = 1", name="one_value"
        ),
        CheckConstraint("number_unit IS NULL OR number_value IS NOT NULL", name="unit_of_number"),
        CheckConstraint("position > 0", name="position_positive"),
    )
