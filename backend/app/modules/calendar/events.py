"""The module's outbox events (D-087, D-093). Ids and times only, never an event's texts.

`services/notices.py` says whom each of these tells.
"""

import uuid
from datetime import datetime
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class EventChanged(BaseModel):
    event_id: uuid.UUID


class InvitationsChanged(BaseModel):
    event_id: uuid.UUID
    user_ids: list[uuid.UUID]


class EventComingUp(BaseModel):
    event_id: uuid.UUID
    # The start the reminder is about: an event moved since is reminded of again.
    starts_at: datetime


INVITED: Final = EventType("calendar.event.invited", InvitationsChanged)
UNINVITED: Final = EventType("calendar.event.uninvited", InvitationsChanged)
# Its time or place changed.
MOVED: Final = EventType("calendar.event.moved", EventChanged)
CANCELLED: Final = EventType("calendar.event.cancelled", EventChanged)
COMING_UP: Final = EventType("calendar.event.coming_up", EventComingUp)
EVENT_TYPES: Final = (INVITED, UNINVITED, MOVED, CANCELLED, COMING_UP)
