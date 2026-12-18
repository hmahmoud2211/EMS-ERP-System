"""The module's outbox events (D-087, D-126). Ids only, never a quotation's texts or figures.

`services/notices.py` says whom each of these tells.
"""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class QuotationAssigned(BaseModel):
    """Somebody else put this person in charge of the quotation."""

    quotation_id: uuid.UUID
    user_id: uuid.UUID


QUOTATION_ASSIGNED: Final = EventType("sales.quotation.assigned", QuotationAssigned)
EVENT_TYPES: Final = (QUOTATION_ASSIGNED,)
