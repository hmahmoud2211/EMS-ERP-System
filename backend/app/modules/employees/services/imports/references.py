"""The records that a file names by their codes (D-112)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee, EmploymentType
from app.modules.employees.services.imports.columns import COLUMNS
from app.modules.employees.services.imports.sheet import Row
from app.modules.organizations.interface import find_codes

# model -> code -> id.
type References = dict[type[Any], dict[str, uuid.UUID]]


async def find_references(
    session: AsyncSession, organization_id: uuid.UUID, rows: Iterable[Row]
) -> References:
    """Those of the organization, whether active or not: the services say which may be used."""
    codes: defaultdict[type[Any], set[str]] = defaultdict(set)
    for row in rows:
        for name, cell in row.cells.items():
            column = COLUMNS[name]
            if column.names is not None:
                codes[column.names].add(column.read(cell))
    return {
        model: await _find(session, organization_id, model, wanted)
        for model, wanted in codes.items()
    }


async def _find(
    session: AsyncSession, organization_id: uuid.UUID, model: type[Any], codes: Collection[str]
) -> dict[str, uuid.UUID]:
    own = {Employee: Employee.employee_code, EmploymentType: EmploymentType.code}
    if model not in own:
        return await find_codes(session, organization_id, model, codes)
    statement = select(own[model], model.id).where(
        model.organization_id == organization_id, own[model].in_(codes)
    )
    return dict((await session.execute(statement)).all())
