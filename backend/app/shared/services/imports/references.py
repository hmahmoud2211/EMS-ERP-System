"""The records that a file names by their codes (D-112, D-174)."""

import uuid
from collections import defaultdict
from collections.abc import Iterable, Mapping
from enum import StrEnum
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.imports.cells import Column
from app.shared.services.imports.parts import References
from app.shared.services.imports.sheet import Row


async def find_by_code[ColumnT: StrEnum](
    session: AsyncSession,
    organization_id: uuid.UUID,
    rows: Iterable[Row[ColumnT]],
    columns: Mapping[ColumnT, Column],
) -> References:
    """For models with a `code`. Those of the organization, whether in use or not: the services say
    which may be chosen."""
    codes: defaultdict[type[Any], set[str]] = defaultdict(set)
    for row in rows:
        for name, cell in row.cells.items():
            column = columns.get(name)
            if column is not None and column.names is not None:
                value = column.read(cell)
                codes[column.names].update(value if isinstance(value, list) else [value])
    found: References = {}
    for model, wanted in codes.items():
        statement = select(model.code, model.id).where(
            model.organization_id == organization_id, model.code.in_(wanted)
        )
        rows_found: Any = await session.execute(statement)
        found[model] = dict(rows_found.all())
    return found
