"""How quotations are numbered, until the organization chooses otherwise (D-088, D-126)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sales.models import QUOTATION
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

QUOTATION_NUMBERS: Final = DocumentType(
    QUOTATION, NumberFormat("QUO-{YYYY}-", 5, ResetPolicy.YEARLY)
)
DOCUMENT_TYPES: Final = (QUOTATION_NUMBERS,)


async def next_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await allocate_number(
        session, QUOTATION_NUMBERS, organization_id, datetime.now(UTC).date()
    )
