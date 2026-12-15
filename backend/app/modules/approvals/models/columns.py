"""Limits and constraint helpers shared by the module's tables."""

from typing import Final

from sqlalchemy import CheckConstraint, ForeignKeyConstraint

CODE_PATTERN: Final = "^[a-z][a-z0-9_]{1,59}$"
STEP_ORDER_RANGE: Final = (1, 30)
SLA_HOURS_RANGE: Final = (1, 2160)
COMMENT_MAX_LENGTH: Final = 2000
REFERENCE_MAX_LENGTH: Final = 64


def same_organization(column: str, table: str) -> ForeignKeyConstraint:
    """A link that can't point into another organization: `(organization_id, <column>)`."""
    return ForeignKeyConstraint(
        ["organization_id", column], [f"{table}.organization_id", f"{table}.id"]
    )


def between(column: str, bounds: tuple[int, int]) -> CheckConstraint:
    return CheckConstraint(f"{column} BETWEEN {bounds[0]} AND {bounds[1]}", name=f"{column}_range")
