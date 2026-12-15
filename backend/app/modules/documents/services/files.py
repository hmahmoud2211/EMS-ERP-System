"""A document's files: what may be uploaded as a version, and who may download it (D-092)."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member
from app.modules.documents.models import DOCUMENT_TYPE, Document, DocumentVersion
from app.modules.documents.permissions import MODULE_ID
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.services.access import DocumentAccess
from app.shared.registries import ModuleRegistry
from app.shared.services.files.attachments import FileOwner, attach
from app.shared.services.files.kinds import ATTACHMENTS, DRAWINGS, FilePurpose

VERSION_FILE: Final = FilePurpose(f"{MODULE_ID}.version", (*ATTACHMENTS, *DRAWINGS))


def file_owner(document: Document) -> FileOwner:
    return FileOwner(document.organization_id, DOCUMENT_TYPE, document.id)


async def add_version(
    session: AsyncSession,
    document: Document,
    file_id: uuid.UUID,
    change_note: str | None,
    uploaded_by: uuid.UUID,
) -> DocumentVersion:
    """Makes the caller's upload the document's current version. `422` unless it is a file they
    uploaded for a document version, inspected, and in no other record."""
    given = await attach(
        session,
        file_owner(document),
        [file_id],
        uploaded_by=uploaded_by,
        purpose=VERSION_FILE.code,
    )
    if not given:
        detail = field_detail("file_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    version = DocumentVersion(
        id=uuid.uuid7(),
        organization_id=document.organization_id,
        document_id=document.id,
        version_no=document.current_version_no,
        file_id=file_id,
        change_note=change_note,
    )
    DocumentRepository(session, document.organization_id).add(version)
    return version


class DocumentReader:
    """The module's `MayRead`: whoever may read a document may download any of its versions."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(self, session: AsyncSession, member: Member, document_id: uuid.UUID) -> bool:
        access = DocumentAccess(session, self.registry, member)
        repository = DocumentRepository(session, member.organization_id)
        if await repository.matches(document_id, await access.readable()):
            return True
        return await access.reviewing(document_id)
