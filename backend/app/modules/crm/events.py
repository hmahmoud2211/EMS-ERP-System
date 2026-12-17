"""The module's outbox events (D-087, D-122). Ids and times only, never a record's texts.

`services/notices.py` says whom each of these tells.
"""

import uuid
from datetime import datetime
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class RecordAssigned(BaseModel):
    """Somebody else put this person in charge of the record."""

    record_id: uuid.UUID
    user_id: uuid.UUID


class ActivityDue(BaseModel):
    activity_id: uuid.UUID
    # The time the reminder is about: an activity moved since is reminded of again.
    scheduled_at: datetime


CUSTOMER_ASSIGNED: Final = EventType("crm.customer.assigned", RecordAssigned)
LEAD_ASSIGNED: Final = EventType("crm.lead.assigned", RecordAssigned)
OPPORTUNITY_ASSIGNED: Final = EventType("crm.opportunity.assigned", RecordAssigned)
ACTIVITY_ASSIGNED: Final = EventType("crm.activity.assigned", RecordAssigned)
ACTIVITY_DUE: Final = EventType("crm.activity.due", ActivityDue)
EVENT_TYPES: Final = (
    CUSTOMER_ASSIGNED,
    LEAD_ASSIGNED,
    OPPORTUNITY_ASSIGNED,
    ACTIVITY_ASSIGNED,
    ACTIVITY_DUE,
)
