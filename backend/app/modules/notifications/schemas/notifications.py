"""A user's notifications (API_CONVENTIONS §4)."""

import uuid
from datetime import datetime

from app.shared.schemas.base import ResponseSchema
from app.shared.services.notification_types import Priority


class NotificationRead(ResponseSchema):
    id: uuid.UUID
    type_code: str
    # In the request's language, with the values the type shows.
    title: str
    body: str
    entity_type: str | None
    entity_id: uuid.UUID | None
    # An app route from the type's declaration (D-091).
    link: str | None
    priority: Priority
    read_at: datetime | None
    created_at: datetime


class UnreadCount(ResponseSchema):
    unread: int


class ReadAllResult(ResponseSchema):
    marked: int
