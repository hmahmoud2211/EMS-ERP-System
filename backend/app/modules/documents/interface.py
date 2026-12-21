"""What other modules may use of `documents` (ARCHITECTURE §6.2)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import DocumentLink
from app.modules.documents.repositories.links import LinkRepository


async def has_documents(
    session: AsyncSession, organization_id: uuid.UUID, record_type: str, record_id: uuid.UUID
) -> bool:
    """Whether documents of the library are linked to the record (D-125). A record that keeps
    some isn't deleted: they would lose what they belong to."""
    return await LinkRepository(session, organization_id).any_of(record_type, record_id)


async def link_of(
    session: AsyncSession, organization_id: uuid.UUID, link_id: uuid.UUID
) -> tuple[str, uuid.UUID, uuid.UUID] | None:
    """The record type, record id, and document of one of the links (D-129), such as the one a
    tender names as its technical offer."""
    link: DocumentLink | None = await LinkRepository(session, organization_id).link(link_id)
    return None if link is None else (link.record_type, link.record_id, link.document_id)
