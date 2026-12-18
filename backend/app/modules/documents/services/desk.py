"""Finding a document to read or to change (D-092). What the caller can't read is `404`; what they
can read but not change is `403`."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.approvals.interface import lock_approval
from app.modules.documents.models import DOCUMENT_TYPE, Document
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.services.access import DocumentAccess
from app.shared.registries import ModuleRegistry
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class DocumentDesk:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.access = DocumentAccess(session, registry, caller)
        self.repository = DocumentRepository(session, caller.organization_id)

    async def to_read(self, document_id: uuid.UUID) -> Document:
        """One the caller may read, also as its reviewer or through a record (D-125)."""
        if not await self.reads(document_id):
            raise AppError(ErrorCode.NOT_FOUND)
        return found(await self.repository.document(document_id))

    async def reads(self, document_id: uuid.UUID) -> bool:
        if await self.repository.matches(document_id, await self.access.readable()):
            return True
        if await self.access.reviewing(document_id):
            return True
        return await self.access.through_records(document_id)

    async def allows(self, document_id: uuid.UUID, permission: str) -> bool:
        """Whether the caller reads the document and their `permission` covers its owner."""
        covered = await self.access.covers(permission, Document.owner_user_id)
        readable = await self.access.readable()
        return await self.repository.matches(document_id, covered & readable)

    async def to_change(
        self, document_id: uuid.UUID, version: int | None, permission: str
    ) -> Document:
        """Locked, after its approval in progress, and still at the version the caller read."""
        await self.to_read(document_id)
        await lock_approval(self.session, self.access.organization_id, DOCUMENT_TYPE, document_id)
        document = found(await self.repository.document(document_id, lock=True))
        if not await self.allows(document_id, permission):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(document.version, version)
        return document
