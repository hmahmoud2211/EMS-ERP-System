"""Shared reference data (DATABASE_SCHEMA §2, kernel layer L0): currencies and countries.

Seeded by migration from ISO 4217 and ISO 3166-1, with names from the Unicode CLDR. Currencies are
managed by finance from P2-09; until then only the seeded currencies exist.
"""

from sqlalchemy import CHAR, CheckConstraint, SmallInteger, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.base import Base, TimestampMixin


class Currency(TimestampMixin, Base):
    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(CHAR(3), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(100))
    name_ar: Mapped[str] = mapped_column(String(100))
    symbol: Mapped[str] = mapped_column(String(10))
    minor_units: Mapped[int] = mapped_column(SmallInteger)
    is_active: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        CheckConstraint("code ~ '^[A-Z]{3}$'", name="code_format"),
        CheckConstraint("minor_units BETWEEN 0 AND 4", name="minor_units_range"),
    )


class Country(TimestampMixin, Base):
    __tablename__ = "countries"

    code: Mapped[str] = mapped_column(CHAR(2), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(100))
    name_ar: Mapped[str] = mapped_column(String(100))

    __table_args__ = (CheckConstraint("code ~ '^[A-Z]{2}$'", name="code_format"),)
