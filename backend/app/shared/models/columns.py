"""Column helpers shared by every module's models (DATABASE_SCHEMA §1)."""

from enum import StrEnum

from sqlalchemy import CheckConstraint, Computed, ForeignKeyConstraint, Index, Text
from sqlalchemy.orm import MappedColumn, mapped_column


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


def same_organization(
    column: str, table: str, ondelete: str | None = None, name: str | None = None
) -> ForeignKeyConstraint:
    """A link that can't point into another organization: `(organization_id, <column>)` (D-054).
    `name` it in full where the convention's name is longer than PostgreSQL's 63 characters."""
    return ForeignKeyConstraint(
        ["organization_id", column],
        [f"{table}.organization_id", f"{table}.id"],
        ondelete=ondelete,
        name=name,
    )


def search_column(*columns: str) -> MappedColumn[str]:
    """`search_text`: what global search matches a record by (D-094), normalized by PostgreSQL
    from the columns named, whatever writes them. Declare `search_index()` beside it. A query of
    the record doesn't load it."""
    texts = " || ' ' || ".join(f"coalesce({column}, '')" for column in columns)
    return mapped_column(
        Text, Computed(f"normalize_search({texts})", persisted=True), deferred=True
    )


def search_index() -> Index:
    """Finds any part of a word in `search_text`, by its trigrams."""
    return Index(
        None,
        "search_text",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
