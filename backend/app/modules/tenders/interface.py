"""Public interface of `tenders`, the only part other modules may import (ARCHITECTURE §6.2).

- `awarded`: a tender the caller sees that was won, for the contract made from it (D-130).
"""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.tenders.enums import TenderStatus
from app.modules.tenders.models import Tender
from app.modules.tenders.services.access import TenderDesk
from app.shared.registries import ModuleRegistry

__all__ = ["Awarded", "awarded"]


@dataclass(frozen=True)
class Awarded:
    tender_id: uuid.UUID
    number: str
    title: str
    customer_id: uuid.UUID
    opportunity_id: uuid.UUID | None
    owner_user_id: uuid.UUID
    currency_code: str
    awarded_value: Decimal
    # The commercial offer, and its revision that was handed in.
    quotation_id: uuid.UUID | None
    revision_no: int | None


async def awarded(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller, tender_id: uuid.UUID
) -> Awarded | None:
    """None unless the caller's `tenders.view` covers it and it was awarded."""
    tender: Tender | None = await TenderDesk(session, registry, caller).seen(tender_id)
    if tender is None or tender.status != TenderStatus.AWARDED or tender.awarded_value is None:
        return None
    return Awarded(
        tender_id=tender.id,
        number=tender.number,
        title=tender.title,
        customer_id=tender.customer_id,
        opportunity_id=tender.opportunity_id,
        owner_user_id=tender.owner_user_id,
        currency_code=tender.currency_code,
        awarded_value=tender.awarded_value,
        quotation_id=tender.quotation_id,
        revision_no=tender.submitted_revision_no,
    )
