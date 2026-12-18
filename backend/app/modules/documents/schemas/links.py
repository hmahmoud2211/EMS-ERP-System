"""Schemas for the links between documents and other modules' records (D-125)."""

import uuid
from datetime import datetime

from app.modules.documents.schemas.documents import DocumentListItem
from app.modules.documents.schemas.records import LinkTo
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ResponseSchema


class DocumentLinkCreate(LinkTo):
    """A document of the library that the caller reads, for a record that they may change."""

    document_id: uuid.UUID


class DocumentLinkRead(ResponseSchema):
    id: uuid.UUID
    record_type: str
    record_id: uuid.UUID
    document: DocumentListItem
    created_by: UserSummary | None
    created_at: datetime
