"""Uploading a file (API_CONVENTIONS §11, SECURITY §11, D-092).

`start` checks what the app declares and signs a URL for exactly that type and size. The app sends
the bytes to storage, into the quarantine. `complete` then reads them back, inspects them, and
writes the bytes it inspected to their permanent key, so nothing sent later can replace them.

A refused file keeps its row, without bytes, and is a security event. Completing twice is harmless:
the second call answers with what the first one decided.
"""

import asyncio
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.integrations.object_storage import URL_SECONDS, ObjectStorage
from app.shared.models.audit import SecurityEventType
from app.shared.models.files import FileStatus, Rejection, StoredFile
from app.shared.services.audit import record_security_event
from app.shared.services.files.inspection import RejectedFileError, inspect, spool
from app.shared.services.files.kinds import ALL_KINDS, FileKind, max_bytes
from app.shared.services.files.names import extension, safe_name
from app.shared.services.files.registry import FileRegistry


@dataclass(frozen=True, slots=True)
class Upload:
    file: StoredFile
    url: str
    # The app must send these exactly; storage refuses the upload otherwise.
    headers: dict[str, str]
    expires_at: datetime


@dataclass(frozen=True)
class FileUploads:
    session: AsyncSession
    storage: ObjectStorage
    registry: FileRegistry
    settings: Settings
    organization_id: uuid.UUID
    user_id: uuid.UUID
    # Whether the organization has its uploads scanned for malware.
    scan: bool = False

    async def start(
        self, purpose: str, file_name: str, content_type: str, size_bytes: int
    ) -> Upload:
        kind, name = self._check(purpose, file_name, content_type, size_bytes)
        file = StoredFile(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            uploaded_by_id=self.user_id,
            purpose=purpose,
            file_name=name,
            content_type=kind.content_type,
            size_bytes=size_bytes,
        )
        self.session.add(file)
        expires_at = datetime.now(UTC) + timedelta(seconds=URL_SECONDS)
        url = self.storage.upload_url(file.quarantine_key, kind.content_type, size_bytes)
        await self.session.commit()
        return Upload(file, url, {"Content-Type": kind.content_type}, expires_at)

    def _check(
        self, purpose: str, file_name: str, content_type: str, size_bytes: int
    ) -> tuple[FileKind, str]:
        allowed = self.registry.purposes.get(purpose)
        if allowed is None:
            detail = field_detail("purpose", FieldErrorCode.INVALID_CHOICE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        kind, name, details = allowed.kind(content_type), safe_name(file_name), []
        if kind is None:
            types = {"allowed": [item.content_type for item in allowed.kinds]}
            details.append(field_detail("content_type", FieldErrorCode.INVALID_CHOICE, types))
        elif size_bytes > (limit := max_bytes(kind, self.settings)):
            details.append(field_detail("size_bytes", FieldErrorCode.OUT_OF_RANGE, {"max": limit}))
        if name is None or (kind is not None and extension(name) not in kind.extensions):
            details.append(field_detail("file_name", FieldErrorCode.INVALID_FORMAT))
        if kind is None or name is None or details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        return kind, name

    async def complete(self, file_id: uuid.UUID) -> StoredFile:
        """`409 conflict` while the bytes haven't arrived, and `422 file_rejected` for a refusal."""
        file = await self._own(file_id)
        if file.status == FileStatus.UPLOADING:
            size = await self.storage.size(file.quarantine_key)
            if size is None:
                raise AppError(ErrorCode.CONFLICT)
            if size == file.size_bytes:
                await self._inspect(file)
            else:
                self._reject(file, Rejection.SIZE)
            await self.session.commit()
            await self.storage.delete(file.quarantine_key)
        if file.status == FileStatus.REJECTED:
            raise rejected(file)
        return file

    async def _own(self, file_id: uuid.UUID) -> StoredFile:
        """The caller's own upload, locked, so two calls don't inspect it twice."""
        statement = (
            select(StoredFile)
            .where(
                StoredFile.organization_id == self.organization_id,
                StoredFile.uploaded_by_id == self.user_id,
                StoredFile.id == file_id,
                StoredFile.status != FileStatus.RELEASED,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        file = (await self.session.execute(statement)).scalar_one_or_none()
        if file is None:
            raise AppError(ErrorCode.NOT_FOUND)
        return file

    async def _inspect(self, file: StoredFile) -> None:
        kind = next(item for item in ALL_KINDS if item.content_type == file.content_type)
        with spool() as content:
            await self.storage.read(file.quarantine_key, content)
            try:
                found = await asyncio.to_thread(inspect, content, kind)
            except RejectedFileError as refusal:
                self._reject(file, refusal.reason)
                return
            with found.content:
                await self.storage.write(file.object_key, found.content, kind.content_type)
        file.size_bytes, file.sha256 = found.size_bytes, found.sha256
        file.status = FileStatus.PENDING_SCAN if self.scan else FileStatus.AVAILABLE
        file.completed_at = datetime.now(UTC)

    def _reject(self, file: StoredFile, reason: Rejection) -> None:
        reject(self.session, file, reason)


def reject(session: AsyncSession, file: StoredFile, reason: Rejection) -> None:
    file.status, file.rejection = FileStatus.REJECTED, reason
    file.completed_at = datetime.now(UTC)
    malware = reason is Rejection.MALWARE
    record_security_event(
        session,
        SecurityEventType.MALWARE_DETECTED if malware else SecurityEventType.FILE_REJECTED,
        user_id=file.uploaded_by_id,
        organization_id=file.organization_id,
        details={"file_id": str(file.id), "purpose": file.purpose, "reason": reason.value},
    )


def rejected(file: StoredFile) -> AppError:
    detail = field_detail("file", FieldErrorCode.INVALID_FORMAT, {"reason": file.rejection})
    return AppError(ErrorCode.FILE_REJECTED, details=[detail])
