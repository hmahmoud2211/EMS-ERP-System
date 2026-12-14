"""Test-only tables for shared-infrastructure tests.

They use their own metadata, so Alembic never sees them and `alembic check` stays clean.
"""

from datetime import date
from decimal import Decimal
from typing import Any, ClassVar

from sqlalchemy import MetaData, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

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
