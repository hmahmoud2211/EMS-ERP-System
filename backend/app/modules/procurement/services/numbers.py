"""How the module's records are numbered, until the organization chooses otherwise (D-088)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.models import SUPPLIER
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

SUPPLIER_NUMBERS: Final = DocumentType(SUPPLIER, NumberFormat("SUP-", 5, ResetPolicy.NEVER))


async def next_supplier_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    today = datetime.now(UTC).date()
    return await allocate_number(session, SUPPLIER_NUMBERS, organization_id, today)
