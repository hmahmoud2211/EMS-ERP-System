"""Files the API makes itself, such as a quotation's PDF (D-092, D-127).

Nothing inspects them: the API wrote every byte, so they are `available` at once. One made for a
record belongs to it, and the record's module decides who reads it. One made for nobody, such as a
preview, is its maker's only, and the cleanup job deletes it within a day.
"""

import hashlib
import io
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.shared.models.files import FileStatus, StoredFile
from app.shared.services.files.attachments import FileOwner
from app.shared.services.files.kinds import FileKind


async def store_made(
    session: AsyncSession,
    storage: ObjectStorage,
    content: bytes,
    *,
    kind: FileKind,
    file_name: str,
    purpose: str,
    made_by: uuid.UUID,
    organization_id: uuid.UUID,
    owner: FileOwner | None = None,
) -> StoredFile:
    """Adds the row, then writes the bytes; the caller commits. A write that fails leaves no row
    once the caller's transaction rolls back."""
    file = StoredFile(
        id=uuid.uuid7(),
        organization_id=organization_id,
        uploaded_by_id=made_by,
        purpose=purpose,
        file_name=file_name,
        content_type=kind.content_type,
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        status=FileStatus.AVAILABLE,
        entity_type=owner.entity_type if owner is not None else None,
        entity_id=owner.entity_id if owner is not None else None,
        completed_at=datetime.now(UTC),
    )
    session.add(file)
    await session.flush()
    await storage.write(file.object_key, io.BytesIO(content), kind.content_type)
    return file
