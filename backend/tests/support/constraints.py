"""Schema-test helpers: the constraint a write violates, and the names the schema defines."""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.base import Base


async def insert(session: AsyncSession, record: object) -> None:
    """Inserts `record` in a savepoint, so a violation leaves the test's transaction usable."""
    async with session.begin_nested():
        session.add(record)
        await session.flush()


async def violated_constraint(session: AsyncSession, record: object) -> str:
    """The name of the constraint that inserting `record` violates. Fails if the insert succeeds."""
    with pytest.raises(IntegrityError) as raised:
        await insert(session, record)
    name: str = raised.value.orig.diag.constraint_name  # type: ignore[union-attr]
    return name


def schema_names() -> set[str]:
    """Every named constraint and index of the application schema."""
    names: set[str] = set()
    for table in Base.metadata.tables.values():
        names |= {str(c.name) for c in table.constraints if c.name}
        names |= {str(index.name) for index in table.indexes if index.name}
    return names
