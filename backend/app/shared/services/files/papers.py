"""Giving a record its papers, and giving them up (D-092, D-101). The record's module decides who
may read them: it registers that as `registry.files.add_owner`."""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.shared.models.papers import PapersMixin
from app.shared.services.files.attachments import FileOwner, attach, release
from app.shared.services.files.kinds import FilePurpose


def file_owner(record: Any) -> FileOwner:
    """Of a saved record, or of one about to be: it has its id and its organization."""
    return FileOwner(record.organization_id, type(record).__audit__.entity_type, record.id)


async def take_files(
    session: AsyncSession,
    record: Any,
    field: str,
    file_ids: Collection[uuid.UUID],
    *,
    purpose: FilePurpose,
    uploaded_by: uuid.UUID,
) -> None:
    """Makes these the record's files, and gives up its others. `422` for one that isn't the
    caller's own inspected upload for this, or is another record's."""
    owner = file_owner(record)
    given = await attach(session, owner, file_ids, uploaded_by=uploaded_by, purpose=purpose.code)
    if not given.issuperset(file_ids):
        detail = field_detail(field, FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    await release(session, owner, keep=file_ids)


async def delete_with_papers(session: AsyncSession, record: Any) -> None:
    """In the caller's transaction. Nobody can read its papers any more."""
    if isinstance(record, PapersMixin):
        await release(session, file_owner(record))
    await session.delete(record)
