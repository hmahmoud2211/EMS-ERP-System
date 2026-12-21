"""The module's outbox events (D-087, D-129). Ids and times only, never a tender's texts.

`services/notices.py` says whom each of these tells.
"""

import uuid
from datetime import datetime
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class TenderAssigned(BaseModel):
    """Somebody else put this person in charge of the tender."""

    tender_id: uuid.UUID
    user_id: uuid.UUID


class DeadlineDue(BaseModel):
    deadline_id: uuid.UUID
    # The time the reminder is about: a deadline moved since is reminded of again.
    due_at: datetime


TENDER_ASSIGNED: Final = EventType("tenders.tender.assigned", TenderAssigned)
DEADLINE_DUE: Final = EventType("tenders.deadline.due", DeadlineDue)
EVENT_TYPES: Final = (TENDER_ASSIGNED, DEADLINE_DUE)
