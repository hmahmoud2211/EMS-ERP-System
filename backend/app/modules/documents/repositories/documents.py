"""Queries for documents and their versions. Repositories never commit (Rule §11).

A document in approval is locked after its approval (`lock_approval`), as the engine does.
"""

import uuid
from collections.abc import Collection

from sqlalchemy import ColumnElement, Select, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.enums import Confidentiality
from app.modules.documents.models import Document, DocumentFolder, DocumentVersion
from app.shared.models.files import FileDownload
from app.shared.services.query import ListQuery, Page, paginate


class DocumentRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _documents(self) -> Select[Document]:
        return select(Document).where(Document.organization_id == self.organization_id)

    def readable(self, visible: ColumnElement[bool]) -> Select[Document]:
        return self._documents().where(visible)

    async def page(self, visible: ColumnElement[bool], query: ListQuery) -> Page[Document]:
        return await paginate(self.session, self.readable(visible), query)

    async def document(self, document_id: uuid.UUID, *, lock: bool = False) -> Document | None:
        statement = self._documents().where(Document.id == document_id)
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def by_id(self, document_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, Document]:
        statement = self._documents().where(Document.id.in_(document_ids))
        return {each.id: each for each in (await self.session.execute(statement)).scalars()}

    async def matches(self, document_id: uuid.UUID, condition: ColumnElement[bool]) -> bool:
        statement = self._documents().where(Document.id == document_id, condition)
        return bool((await self.session.execute(select(statement.exists()))).scalar_one())

    def _versions(self) -> Select[DocumentVersion]:
        return select(DocumentVersion).where(
            DocumentVersion.organization_id == self.organization_id
        )

    async def versions(self, document_id: uuid.UUID) -> list[DocumentVersion]:
        """Newest first."""
        statement = (
            self._versions()
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_no.desc())
        )
        return list((await self.session.execute(statement)).scalars())

    async def current_versions(
        self, documents: Collection[Document]
    ) -> dict[uuid.UUID, DocumentVersion]:
        """Each document's current version, by document."""
        if not documents:
            return {}
        current = [(document.id, document.current_version_no) for document in documents]
        statement = self._versions().where(
            tuple_(DocumentVersion.document_id, DocumentVersion.version_no).in_(current)
        )
        rows = (await self.session.execute(statement)).scalars()
        return {version.document_id: version for version in rows}

    async def current_version(self, document: Document) -> DocumentVersion:
        return (await self.current_versions([document]))[document.id]

    async def effective_level(self, document: Document) -> Confidentiality:
        """The stricter of the document's level and its folder's."""
        own = Confidentiality(document.confidentiality)
        if document.folder_id is None:
            return own
        statement = select(DocumentFolder.confidentiality).where(
            DocumentFolder.organization_id == self.organization_id,
            DocumentFolder.id == document.folder_id,
        )
        folder = Confidentiality((await self.session.execute(statement)).scalar_one())
        return max(own, folder, key=lambda level: level.rank)

    async def downloads(self, document_id: uuid.UUID, query: ListQuery) -> Page[FileDownload]:
        files = (
            self._versions()
            .where(DocumentVersion.document_id == document_id)
            .with_only_columns(DocumentVersion.file_id)
        )
        statement = select(FileDownload).where(
            FileDownload.organization_id == self.organization_id, FileDownload.file_id.in_(files)
        )
        return await paginate(self.session, statement, query)

    async def reopen_retention(self, policy_id: uuid.UUID) -> None:
        """The policy has changed: it is to be carried out again, as it is now. So no document is
        deleted on the notice its old terms gave."""
        statement = (
            update(Document)
            .where(
                Document.organization_id == self.organization_id,
                Document.retention_policy_id == policy_id,
                Document.retention_applied_at.is_not(None),
            )
            .values(retention_applied_at=None)
            .execution_options(synchronize_session=False)
        )
        await self.session.execute(statement)

    def add(self, record: Document | DocumentVersion) -> None:
        self.session.add(record)
