"""Test-only tables for shared-infrastructure tests.

They use their own metadata, so Alembic never sees them and `alembic check` stays clean.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any, ClassVar

from sqlalchemy import ForeignKey, MetaData, Numeric, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.base import (
    NAMING_CONVENTION,
    Base,
    TimestampMixin,
    UuidPrimaryKeyMixin,
    VersionMixin,
)


class FixtureBase(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map: ClassVar[dict[Any, Any]] = Base.type_annotation_map


class QueryItem(UuidPrimaryKeyMixin, TimestampMixin, VersionMixin, FixtureBase):
    """A synthetic record with one column of each type the query helpers support."""

    __tablename__ = "fixture_query_items"

    name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(20))
    priority: Mapped[int]
    amount: Mapped[Decimal] = mapped_column(Numeric(19, 4))
    due_on: Mapped[date | None]
    is_active: Mapped[bool] = mapped_column(default=True)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(20)), default=list)


class FixtureParent(UuidPrimaryKeyMixin, FixtureBase):
    """A record with a unique code, for constraint-mapping tests."""

    __tablename__ = "fixture_parents"

    code: Mapped[str] = mapped_column(String(20), unique=True)


class FixtureChild(UuidPrimaryKeyMixin, FixtureBase):
    """A record that refers to a FixtureParent, for foreign-key tests."""

    __tablename__ = "fixture_children"

    parent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("fixture_parents.id"))


class AuditedItem(UuidPrimaryKeyMixin, TimestampMixin, VersionMixin, FixtureBase):
    """A synthetic audited record: a redacted column, a hashed one, and an ignored counter."""

    __tablename__ = "fixture_audited_items"
    __audit__ = AuditPolicy(
        "fixtures.audited_item", redacted=frozenset({"note"}), ignored=frozenset({"views"})
    )

    organization_id: Mapped[uuid.UUID | None]
    name: Mapped[str] = mapped_column(String(100))
    amount: Mapped[Decimal] = mapped_column(Numeric(19, 4))
    note: Mapped[str | None] = mapped_column(String(100))
    token_hash: Mapped[str | None] = mapped_column(String(64))
    views: Mapped[int] = mapped_column(default=0)
