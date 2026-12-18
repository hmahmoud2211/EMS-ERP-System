"""Queries for the links between documents and other modules' records (D-125). Repositories never
commit (Rule §11)."""

import uuid

from sqlalchemy import ColumnElement, Select, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import Document, DocumentLink
from app.modules.documents.schemas.records import LinkTo
from app.shared.services.query import ListQuery, Page, paginate


class LinkRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _links(self) -> Select[DocumentLink]:
        return select(DocumentLink).where(DocumentLink.organization_id == self.organization_id)

    def add(self, link: DocumentLink) -> None:
        self.session.add(link)

    async def link(self, link_id: uuid.UUID) -> DocumentLink | None:
        statement = self._links().where(DocumentLink.id == link_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page_of(
        self, record: LinkTo, visible: ColumnElement[bool], query: ListQuery
    ) -> Page[DocumentLink]:
        """The record's links to documents that are `visible`."""
        statement = (
            self._links()
            .join(
                Document,
                and_(
                    Document.organization_id == DocumentLink.organization_id,
                    Document.id == DocumentLink.document_id,
                ),
            )
            .where(
                DocumentLink.record_type == record.record_type,
                DocumentLink.record_id == record.record_id,
                visible,
            )
        )
        return await paginate(self.session, statement, query)

    async def any_of(self, record_type: str, record_id: uuid.UUID) -> bool:
        statement = self._links().where(
            DocumentLink.record_type == record_type, DocumentLink.record_id == record_id
        )
        return bool((await self.session.execute(select(statement.exists()))).scalar_one())
