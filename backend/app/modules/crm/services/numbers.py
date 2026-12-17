"""How the CRM's records are numbered, until the organization chooses otherwise (D-088, D-121)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.models import CUSTOMER, LEAD, OPPORTUNITY
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

CUSTOMER_NUMBERS: Final = DocumentType(CUSTOMER, NumberFormat("CUS-", 5, ResetPolicy.NEVER))
LEAD_NUMBERS: Final = DocumentType(LEAD, NumberFormat("LEAD-{YYYY}-", 5, ResetPolicy.YEARLY))
OPPORTUNITY_NUMBERS: Final = DocumentType(
    OPPORTUNITY, NumberFormat("OPP-{YYYY}-", 5, ResetPolicy.YEARLY)
)
DOCUMENT_TYPES: Final = (CUSTOMER_NUMBERS, LEAD_NUMBERS, OPPORTUNITY_NUMBERS)


async def next_number(
    session: AsyncSession, document_type: DocumentType, organization_id: uuid.UUID
) -> str:
    return await allocate_number(session, document_type, organization_id, datetime.now(UTC).date())
