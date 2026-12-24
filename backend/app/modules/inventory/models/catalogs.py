"""The lists that products are described with (DATABASE_SCHEMA §20, D-161)."""

import uuid
from typing import Any, Final

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check
from app.shared.models.tenant import TenantMixin

# Stock keeps quantities as numeric(18,4).
DECIMAL_PLACES_RANGE: Final = (0, 4)


class CatalogEntry(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """An entry to choose from. Out of use, it stays on the products that have it."""

    __abstract__ = True

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200), sort_order=-79)
    name_ar: Mapped[str | None] = mapped_column(String(200), sort_order=-79)
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )


def catalog_rules() -> tuple[Any, ...]:
    return (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


class UnitOfMeasure(CatalogEntry):
    """What a product is counted in: pieces, metres, kilograms."""

    __tablename__ = "units_of_measure"
    __audit__ = AuditPolicy("inventory.unit_of_measure")

    # How finely it is counted: 0 for whole pieces. It never changes, since quantities rely on it.
    decimal_places: Mapped[int] = mapped_column(SmallInteger)

    __table_args__ = (*catalog_rules(), between("decimal_places", DECIMAL_PLACES_RANGE))


class Manufacturer(CatalogEntry):
    """Who makes a product, which isn't who sells it."""

    __tablename__ = "manufacturers"
    __audit__ = AuditPolicy("inventory.manufacturer")

    country_code: Mapped[str | None] = mapped_column(ForeignKey("countries.code"))
    website: Mapped[str | None] = mapped_column(String(200))

    __table_args__ = catalog_rules()


class ProductCategory(CatalogEntry):
    """A tree (`app.shared.services.tree`), such as flow meters under sensors."""

    __tablename__ = "product_categories"
    __audit__ = AuditPolicy("inventory.product_category", ignored=frozenset({"path"}))

    parent_id: Mapped[uuid.UUID | None]
    path: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        *catalog_rules(),
        # Named here: the convention's name is longer than PostgreSQL allows.
        ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["product_categories.organization_id", "product_categories.id"],
            name="fk_product_categories_parent",
        ),
        Index(None, "organization_id", "parent_id"),
        # A subtree is a prefix of the path.
        Index(None, "path", postgresql_ops={"path": "text_pattern_ops"}),
    )
