"""Events the communication module records in the outbox (D-087, D-111). Ids only."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class AnnouncementPublished(BaseModel):
    announcement_id: uuid.UUID


PUBLISHED: Final = EventType("communication.announcement.published", AnnouncementPublished)

EVENT_TYPES: Final = (PUBLISHED,)
