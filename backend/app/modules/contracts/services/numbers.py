"""How contracts are numbered, until the organization chooses otherwise (D-088, D-130)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.contracts.models import CONTRACT
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

CONTRACT_NUMBERS: Final = DocumentType(CONTRACT, NumberFormat("CON-{YYYY}-", 5, ResetPolicy.YEARLY))
DOCUMENT_TYPES: Final = (CONTRACT_NUMBERS,)


async def next_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await allocate_number(
        session, CONTRACT_NUMBERS, organization_id, datetime.now(UTC).date()
    )
