"""Queries for document folders. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection

from sqlalchemy import Select, literal, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.documents.enums import Confidentiality
from app.modules.documents.models import DocumentFolder
from app.shared.services.query import ListQuery, Page, paginate


class FolderRepository:
    """Folders of the organization, of the levels the caller may see."""

    def __init__(
        self,
        session: AsyncSession,
        organization_id: uuid.UUID,
        levels: Collection[Confidentiality] = tuple(Confidentiality),
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.levels = levels

    def _folders(self) -> Select[DocumentFolder]:
        return select(DocumentFolder).where(
            DocumentFolder.organization_id == self.organization_id,
            DocumentFolder.confidentiality.in_(self.levels),
        )

    async def page(self, query: ListQuery) -> Page[DocumentFolder]:
        return await paginate(self.session, self._folders(), query)

    async def folder(self, folder_id: uuid.UUID) -> DocumentFolder | None:
        statement = self._folders().where(DocumentFolder.id == folder_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def by_id(self, folder_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, DocumentFolder]:
        if not folder_ids:
            return {}
        statement = self._folders().where(DocumentFolder.id.in_(folder_ids))
        return {row.id: row for row in (await self.session.execute(statement)).scalars()}

    async def lineage(self, folder_id: uuid.UUID) -> list[DocumentFolder]:
        """The folders above it, from the top, and the folder itself."""
        start = (
            select(DocumentFolder.id, DocumentFolder.parent_id, literal(0).label("steps"))
            .where(
                DocumentFolder.organization_id == self.organization_id,
                DocumentFolder.id == folder_id,
            )
            .cte("lineage", recursive=True)
        )
        parent = aliased(DocumentFolder)
        above = start.union_all(
            select(parent.id, parent.parent_id, start.c.steps + 1).where(
                parent.id == start.c.parent_id
            )
        )
        statement = (
            select(DocumentFolder)
            .join(above, above.c.id == DocumentFolder.id)
            .order_by(above.c.steps.desc())
        )
        return list((await self.session.execute(statement)).scalars())

    async def below(self, folder_id: uuid.UUID) -> list[tuple[DocumentFolder, int]]:
        """Every folder inside it, at any depth, with how many levels down it is."""
        start = (
            select(DocumentFolder.id, literal(1).label("depth"))
            .where(
                DocumentFolder.organization_id == self.organization_id,
                DocumentFolder.parent_id == folder_id,
            )
            .cte("below", recursive=True)
        )
        child = aliased(DocumentFolder)
        inside = start.union_all(
            select(child.id, start.c.depth + 1).where(child.parent_id == start.c.id)
        )
        statement = select(DocumentFolder, inside.c.depth).join(
            inside, inside.c.id == DocumentFolder.id
        )
        return [(row[0], row[1]) for row in await self.session.execute(statement)]

    def add(self, folder: DocumentFolder) -> None:
        self.session.add(folder)
