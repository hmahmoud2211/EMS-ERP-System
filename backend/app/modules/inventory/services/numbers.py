"""How products and stock operations are numbered, until the organization chooses otherwise (D-088,
D-161, D-162)."""

import uuid
from datetime import UTC, date, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import PRODUCT, STOCK_OPERATION
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

PRODUCT_NUMBERS: Final = DocumentType(PRODUCT, NumberFormat("PRD-", 5, ResetPolicy.NEVER))
OPERATION_NUMBERS: Final = DocumentType(
    STOCK_OPERATION, NumberFormat("STK-{YYYY}-", 5, ResetPolicy.YEARLY)
)


async def next_product_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    today = datetime.now(UTC).date()
    return await allocate_number(session, PRODUCT_NUMBERS, organization_id, today)


async def next_operation_number(session: AsyncSession, organization_id: uuid.UUID, on: date) -> str:
    return await allocate_number(session, OPERATION_NUMBERS, organization_id, on)
