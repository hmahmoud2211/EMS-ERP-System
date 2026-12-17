"""Which record a file belongs to (D-092).

A module calls these in its own transaction, beside its change. A user attaches only files they
uploaded themselves for that purpose, and that belong to no other record. A file its record gives
up is `released`: nobody can read it any more, and the cleanup job deletes it.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.files import FileStatus, StoredFile

USABLE = (FileStatus.PENDING_SCAN, FileStatus.AVAILABLE)


@dataclass(frozen=True, slots=True)
class FileOwner:
    """The record, whose type has a `MayRead` in the file registry."""

    organization_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID


async def files_of(session: AsyncSession, owner: FileOwner) -> list[StoredFile]:
    statement = select(StoredFile).where(
        StoredFile.organization_id == owner.organization_id,
        StoredFile.entity_type == owner.entity_type,
        StoredFile.entity_id == owner.entity_id,
    )
    return list((await session.execute(statement.order_by(StoredFile.id))).scalars())


async def files_of_each(
    session: AsyncSession, owners: Collection[FileOwner]
) -> dict[uuid.UUID, list[StoredFile]]:
    """The files of several records of one type in one organization, by the record's id."""
    if not owners:
        return {}
    [(organization_id, entity_type)] = {(each.organization_id, each.entity_type) for each in owners}
    statement = select(StoredFile).where(
        StoredFile.organization_id == organization_id,
        StoredFile.entity_type == entity_type,
        StoredFile.entity_id.in_([each.entity_id for each in owners]),
    )
    files = defaultdict(list)
    for file in (await session.execute(statement.order_by(StoredFile.id))).scalars():
        if file.entity_id is not None:
            files[file.entity_id].append(file)
    return files


async def files_by_id(
    session: AsyncSession, organization_id: uuid.UUID, file_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StoredFile]:
    if not file_ids:
        return {}
    statement = select(StoredFile).where(
        StoredFile.organization_id == organization_id, StoredFile.id.in_(file_ids)
    )
    return {file.id: file for file in (await session.execute(statement)).scalars()}


async def attach(
    session: AsyncSession,
    owner: FileOwner,
    file_ids: Collection[uuid.UUID],
    *,
    uploaded_by: uuid.UUID,
    purpose: str,
) -> frozenset[uuid.UUID]:
    """Gives the record the files that may be given to it, or are its already; returns their ids.
    The caller refuses the request when some are missing."""
    if not file_ids:
        return frozenset()
    statement = (
        select(StoredFile)
        .where(
            StoredFile.organization_id == owner.organization_id,
            StoredFile.id.in_(file_ids),
            StoredFile.purpose == purpose,
            StoredFile.status.in_(USABLE),
        )
        .order_by(StoredFile.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    attached = set()
    for file in (await session.execute(statement)).scalars():
        if (file.entity_type, file.entity_id) == (owner.entity_type, owner.entity_id):
            attached.add(file.id)
        elif file.entity_id is None and file.uploaded_by_id == uploaded_by:
            file.entity_type, file.entity_id = owner.entity_type, owner.entity_id
            attached.add(file.id)
    await session.flush()  # `release` and a second `attach` read the table, not the session.
    return frozenset(attached)


async def release(
    session: AsyncSession, owner: FileOwner, *, keep: Collection[uuid.UUID] = ()
) -> None:
    """Gives up the record's files, except `keep`."""
    statement = (
        update(StoredFile)
        .where(
            StoredFile.organization_id == owner.organization_id,
            StoredFile.entity_type == owner.entity_type,
            StoredFile.entity_id == owner.entity_id,
            StoredFile.id.not_in(keep),
        )
        .values(entity_type=None, entity_id=None, rejection=None, status=FileStatus.RELEASED)
    )
    await session.execute(statement, execution_options={"synchronize_session": False})
