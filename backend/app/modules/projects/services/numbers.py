"""How projects are numbered, until the organization chooses otherwise (D-088, D-135)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import PROJECT
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

PROJECT_NUMBERS: Final = DocumentType(PROJECT, NumberFormat("PRJ-{YYYY}-", 5, ResetPolicy.YEARLY))
DOCUMENT_TYPES: Final = (PROJECT_NUMBERS,)


async def next_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await allocate_number(
        session, PROJECT_NUMBERS, organization_id, datetime.now(UTC).date()
    )
