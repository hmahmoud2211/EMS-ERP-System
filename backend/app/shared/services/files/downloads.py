"""Downloading a file (API_CONVENTIONS §11, SECURITY §11, D-092).

The rules of the record it belongs to decide who may, and every URL handed out is recorded. A file
that belongs to no record yet is its uploader's only. Anyone else's looks missing (`404`).
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Member
from app.integrations.object_storage import URL_SECONDS, ObjectStorage
from app.shared.models.files import FileDownload, FileStatus, StoredFile
from app.shared.services.files.registry import FileRegistry


@dataclass(frozen=True, slots=True)
class Download:
    url: str
    expires_at: datetime


@dataclass(frozen=True)
class FileDownloads:
    session: AsyncSession
    storage: ObjectStorage
    registry: FileRegistry
    member: Member

    async def get(self, file_id: uuid.UUID) -> StoredFile:
        statement = select(StoredFile).where(
            StoredFile.organization_id == self.member.organization_id,
            StoredFile.id == file_id,
            StoredFile.status != FileStatus.RELEASED,
        )
        file = (await self.session.execute(statement)).scalar_one_or_none()
        if file is None or not await self._may_read(file):
            raise AppError(ErrorCode.NOT_FOUND)
        return file

    async def _may_read(self, file: StoredFile) -> bool:
        if file.entity_type is None or file.entity_id is None:
            return file.uploaded_by_id == self.member.principal.user_id
        may_read = self.registry.owners.get(file.entity_type)
        return may_read is not None and await may_read(self.session, self.member, file.entity_id)

    async def url(self, file_id: uuid.UUID) -> Download:
        """`409 conflict` unless the file is available."""
        file = await self.get(file_id)
        if file.status != FileStatus.AVAILABLE:
            raise AppError(ErrorCode.CONFLICT)
        self.session.add(
            FileDownload(
                organization_id=file.organization_id,
                file_id=file.id,
                user_id=self.member.principal.user_id,
            )
        )
        expires_at = datetime.now(UTC) + timedelta(seconds=URL_SECONDS)
        url = self.storage.download_url(file.object_key, file.file_name, file.content_type)
        await self.session.commit()
        return Download(url, expires_at)
