"""Queries for document categories and retention policies (Rule §11: never commits)."""

import uuid
from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import DocumentCategory, RetentionPolicy
from app.shared.services.query import ListQuery, Page, paginate


class CatalogRepository[RecordT: (DocumentCategory, RetentionPolicy)]:
    """One of the organization's two lists documents refer to."""

    def __init__(
        self, session: AsyncSession, organization_id: uuid.UUID, model: type[RecordT]
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.model: type[RecordT] = model

    async def page(self, query: ListQuery) -> Page[RecordT]:
        statement = select(self.model).where(self.model.organization_id == self.organization_id)
        return await paginate(self.session, statement, query)

    async def get(self, record_id: uuid.UUID) -> RecordT | None:
        return (await self.by_id([record_id])).get(record_id)

    async def by_id(self, record_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, RecordT]:
        if not record_ids:
            return {}
        statement = select(self.model).where(
            self.model.organization_id == self.organization_id, self.model.id.in_(record_ids)
        )
        return {record.id: record for record in (await self.session.execute(statement)).scalars()}

    def add(self, record: RecordT) -> None:
        self.session.add(record)
