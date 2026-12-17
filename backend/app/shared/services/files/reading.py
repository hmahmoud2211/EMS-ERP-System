"""Reading an upload in the API itself, such as a file of records to import (D-112).

Nothing keeps such a file: it belongs to no record, so only whoever uploaded it can open it, and
the cleanup job deletes it within a day, or as soon as it is done with.
"""

import io
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.integrations.object_storage import ObjectStorage
from app.shared.models.files import FileStatus, StoredFile
from app.shared.services.files.attachments import USABLE
from app.shared.services.files.kinds import FilePurpose


async def own_upload(
    session: AsyncSession,
    organization_id: uuid.UUID,
    file_id: uuid.UUID,
    *,
    purpose: FilePurpose,
    uploaded_by: uuid.UUID,
) -> StoredFile:
    """`422` for `file_id` unless it is the user's own inspected upload for this, in no record, and
    `409 conflict` while its scan isn't done."""
    statement = select(StoredFile).where(
        StoredFile.organization_id == organization_id,
        StoredFile.id == file_id,
        StoredFile.purpose == purpose.code,
        StoredFile.uploaded_by_id == uploaded_by,
        StoredFile.entity_id.is_(None),
        StoredFile.status.in_(USABLE),
    )
    file = (await session.execute(statement)).scalar_one_or_none()
    if file is None:
        detail = field_detail("file_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    if file.status != FileStatus.AVAILABLE:
        raise AppError(ErrorCode.CONFLICT)
    return file


async def read_bytes(storage: ObjectStorage, file: StoredFile) -> bytes:
    """All of it: the caller has checked its size."""
    content = io.BytesIO()
    await storage.read(file.object_key, content)
    return content.getvalue()


def done_with(file: StoredFile) -> None:
    """In the caller's transaction. Nobody can read it any more, and the cleanup job deletes it."""
    file.status = FileStatus.RELEASED
