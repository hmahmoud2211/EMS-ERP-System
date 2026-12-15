"""A document's versions, and who downloaded them (D-092)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.documents import permissions
from app.modules.documents.enums import DOCUMENT, LOCKED
from app.modules.documents.exceptions import DocumentsError, documents_error
from app.modules.documents.models import Document, DocumentVersion
from app.modules.documents.schemas.documents import VersionCreate
from app.modules.documents.services.access import Caller
from app.modules.documents.services.desk import DocumentDesk
from app.modules.documents.services.files import add_version
from app.shared.models.files import FileDownload
from app.shared.registries import ModuleRegistry
from app.shared.services.query import ListQuery, Page


class VersionService:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.desk = DocumentDesk(session, registry, caller)
        self.user_id = caller.principal.user_id

    async def add(self, document_id: uuid.UUID, payload: VersionCreate) -> Document:
        """Starts the retention period again, and makes a decided document a draft: the decision
        was about the version before it."""
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        if document.status in LOCKED:
            raise documents_error(DocumentsError.NOT_EDITABLE)
        if DOCUMENT.can("revise", document.status):
            document.status = DOCUMENT.target("revise", document.status)
        document.current_version_no += 1
        document.retention_applied_at = None
        await add_version(
            self.session, document, payload.file_id, payload.change_note, self.user_id
        )
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def of(self, document_id: uuid.UUID) -> list[DocumentVersion]:
        await self.desk.to_read(document_id)
        return await self.desk.repository.versions(document_id)

    async def downloads(self, document_id: uuid.UUID, query: ListQuery) -> Page[FileDownload]:
        """For those who may change the document; its other readers get `403`."""
        await self.desk.to_read(document_id)
        if not await self.desk.allows(document_id, permissions.UPDATE):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        return await self.desk.repository.downloads(document_id, query)
