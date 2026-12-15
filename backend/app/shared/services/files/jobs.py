"""The file jobs (D-092): the malware scan, and deleting files that no record needs.

The scan waits for the scanner: while it isn't configured or can't be reached, files stay
`pending_scan` and can't be downloaded. An infected file is refused first, and its bytes deleted
then: deleting them first could leave a file that can never be scanned, which would stop the scan
for everyone. Deleting an unneeded file removes the bytes first, then the row, so a crash between
the two is finished by the next run.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.clamav import ScannerUnavailableError, find_malware
from app.integrations.object_storage import ObjectStorage, StorageUnavailableError
from app.shared.models.files import FileStatus, Rejection, StoredFile
from app.shared.services.files.inspection import spool
from app.shared.services.files.uploads import reject
from app.shared.services.jobs import JobContext

logger = logging.getLogger("ems.files")

BATCH_SIZE: Final = 100
# An upload that no record took, such as from an abandoned form.
ABANDONED_AFTER: Final = timedelta(hours=24)


async def scan_pending(context: JobContext, storage: ObjectStorage | None = None) -> int:
    """Scans up to a batch of waiting files, one transaction each; returns how many."""
    settings = context.settings
    storage = storage or ObjectStorage(settings)
    scanned = 0
    while scanned < BATCH_SIZE:
        async with context.sessions() as session:
            file = await _next(session, StoredFile.status == FileStatus.PENDING_SCAN)
            if file is None:
                break
            if settings.clamav_host is None:
                logger.warning("files wait for a malware scanner, but none is configured")
                break
            try:
                with spool() as content:
                    await storage.read(file.object_key, content)
                    content.seek(0)
                    infected = await find_malware(
                        content,
                        settings.clamav_host,
                        settings.clamav_port,
                        settings.clamav_timeout_seconds,
                    )
            except (ScannerUnavailableError, StorageUnavailableError) as error:
                logger.warning("malware scan failed", extra={"error": str(error)})
                break
            if infected:
                reject(session, file, Rejection.MALWARE)
            else:
                file.status = FileStatus.AVAILABLE
            await session.commit()
        scanned += 1
        if infected:
            await _delete_infected(storage, file)
    return scanned


async def _delete_infected(storage: ObjectStorage, file: StoredFile) -> None:
    try:
        await storage.delete(file.object_key)
    except StorageUnavailableError as error:  # Nobody can download a refused file.
        extra = {"file_id": str(file.id), "error": str(error)}
        logger.error("the bytes of an infected file were not deleted", extra=extra)


async def delete_unneeded(
    context: JobContext, storage: ObjectStorage | None = None, now: datetime | None = None
) -> int:
    """Deletes released files, and uploads no record took within a day; returns how many."""
    storage = storage or ObjectStorage(context.settings)
    cutoff = (now or datetime.now(UTC)) - ABANDONED_AFTER
    unneeded = StoredFile.entity_id.is_(None) & or_(
        StoredFile.status == FileStatus.RELEASED, StoredFile.created_at < cutoff
    )
    deleted = 0
    while True:
        async with context.sessions() as session:
            file = await _next(session, unneeded)
            if file is None:
                return deleted
            try:
                await storage.delete(file.quarantine_key, file.object_key)
            except StorageUnavailableError as error:
                logger.warning("file cleanup stopped", extra={"error": str(error)})
                return deleted
            await session.delete(file)
            await session.commit()
        deleted += 1


async def _next(session: AsyncSession, condition: ColumnElement[bool]) -> StoredFile | None:
    statement = (
        select(StoredFile)
        .where(condition)
        .order_by(StoredFile.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    return (await session.execute(statement)).scalar_one_or_none()
