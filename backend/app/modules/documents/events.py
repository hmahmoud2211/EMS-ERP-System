"""The module's outbox events (D-087, D-092). Ids and dates only, never a document's content.

`services/notices.py` says whom each of these tells.
"""

import uuid
from datetime import date
from typing import Final

from pydantic import BaseModel

from app.modules.documents.enums import RetentionAction
from app.shared.services.outbox import EventType


class DocumentExpiring(BaseModel):
    document_id: uuid.UUID
    expires_on: date


class RetentionEnded(BaseModel):
    document_id: uuid.UUID
    # What the policy did, at that moment.
    action: RetentionAction


EXPIRING: Final = EventType("documents.document.expiring", DocumentExpiring)
RETENTION_ENDED: Final = EventType("documents.document.retention_ended", RetentionEnded)
EVENT_TYPES: Final = (EXPIRING, RETENTION_ENDED)
