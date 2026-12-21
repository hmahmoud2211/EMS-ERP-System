"""How tenders are numbered, until the organization chooses otherwise (D-088, D-129)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.interface import allocate_number
from app.modules.tenders.models import TENDER
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

TENDER_NUMBERS: Final = DocumentType(TENDER, NumberFormat("TND-{YYYY}-", 5, ResetPolicy.YEARLY))
DOCUMENT_TYPES: Final = (TENDER_NUMBERS,)


async def next_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await allocate_number(session, TENDER_NUMBERS, organization_id, datetime.now(UTC).date())
