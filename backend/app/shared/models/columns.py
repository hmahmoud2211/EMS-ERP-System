"""Column helpers shared by every module's models (DATABASE_SCHEMA §1)."""

from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKeyConstraint


def enum_check(column: str, values: type[StrEnum]) -> CheckConstraint:
    """`CHECK (column IN (...))` built from a Python enum, named `ck_<table>_<column>`.

    Enumerations are stored as varchar with a CHECK constraint, never as PostgreSQL ENUM types.
    The values come from code, never from user input.
    """
    allowed = ", ".join(f"'{member.value}'" for member in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


def any_present(name: str, *columns: str) -> CheckConstraint:
    """At least one of the columns is not null, e.g. a bilingual name pair (D-018)."""
    condition = " OR ".join(f"{column} IS NOT NULL" for column in columns)
    return CheckConstraint(condition, name=name)


def between(column: str, bounds: tuple[int, int]) -> CheckConstraint:
    return CheckConstraint(f"{column} BETWEEN {bounds[0]} AND {bounds[1]}", name=f"{column}_range")


def same_organization(column: str, table: str, ondelete: str | None = None) -> ForeignKeyConstraint:
    """A link that can't point into another organization: `(organization_id, <column>)` (D-054)."""
    return ForeignKeyConstraint(
        ["organization_id", column],
        [f"{table}.organization_id", f"{table}.id"],
        ondelete=ondelete,
    )
