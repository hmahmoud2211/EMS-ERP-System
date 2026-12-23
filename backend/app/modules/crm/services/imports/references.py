"""The records that a file of customers names (D-132)."""

import uuid
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.models.catalogs import CustomerSegment
from app.modules.crm.services.imports.columns import CustomerColumn
from app.modules.crm.services.imports.rows import Row
from app.shared.services.imports.parts import References


async def find_references(
    session: AsyncSession, organization_id: uuid.UUID, rows: Iterable[Row]
) -> References:
    """Segments by their name in either language, in any case, whether in use or not: the service
    says which may be chosen."""
    if not any(CustomerColumn.SEGMENT in row.cells for row in rows):
        return {}
    statement = select(CustomerSegment.name_en, CustomerSegment.name_ar, CustomerSegment.id).where(
        CustomerSegment.organization_id == organization_id
    )
    segments: dict[str, uuid.UUID] = {}
    for name_en, name_ar, segment_id in (await session.execute(statement)).all():
        for name in (name_en, name_ar):
            if name:
                segments.setdefault(name.casefold(), segment_id)
    return {CustomerSegment: segments}
