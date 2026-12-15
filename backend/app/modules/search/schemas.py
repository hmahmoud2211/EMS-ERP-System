"""Schemas for global search (D-094)."""

import uuid
from datetime import datetime

from app.shared.schemas.base import ResponseSchema


class SearchResult(ResponseSchema):
    # `<module>.<entity>`, such as `documents.document`.
    entity_type: str
    entity_id: uuid.UUID
    # Both in the caller's language, or the other one where the record has only that.
    title: str
    subtitle: str | None
    # Only of a calendar event: the same title may come back on many days.
    starts_at: datetime | None
    # The app's route to the record.
    link: str


class SearchResults(ResponseSchema):
    """The best matches first. There is no next page: each module's own list has the rest."""

    items: list[SearchResult]
    has_more: bool
