"""How products are numbered, until the organization chooses otherwise (D-088, D-161)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import PRODUCT
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

PRODUCT_NUMBERS: Final = DocumentType(PRODUCT, NumberFormat("PRD-", 5, ResetPolicy.NEVER))


async def next_product_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    today = datetime.now(UTC).date()
    return await allocate_number(session, PRODUCT_NUMBERS, organization_id, today)
