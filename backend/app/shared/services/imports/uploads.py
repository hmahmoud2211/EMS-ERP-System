"""The file to import, and the check that adds its rows and takes them back (D-112).

The check goes through the same services as the import, so a file that passes can be imported,
and the file can't bring in what the form would refuse. The import is all or nothing.
"""

import uuid
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import FilePurpose
from app.shared.services.files.reading import own_upload, read_bytes
from app.shared.services.imports.problems import MAX_ISSUES, Issue, Issues
from app.shared.services.imports.sheet import MAX_BYTES, Sheet, SheetRules, read_sheet


@dataclass(frozen=True, slots=True)
class ImportFile[ColumnT: StrEnum]:
    """A module's file to import: what it is uploaded for, and what it holds."""

    purpose: FilePurpose
    rules: SheetRules[ColumnT]
    # In the module's own words, with the most rows as `max`.
    too_large: StrEnum


@dataclass(frozen=True, slots=True)
class ImportFindings:
    """What a file came to. A module's own adds how many records it has."""

    # By row.
    all_issues: list[Issue] = field(default_factory=list)

    @property
    def issue_count(self) -> int:
        return len(self.all_issues)

    @property
    def issues(self) -> list[Issue]:
        return self.all_issues[:MAX_ISSUES]


async def read_upload[ColumnT: StrEnum](
    session: AsyncSession,
    storage: ObjectStorage,
    uploader: tuple[uuid.UUID, uuid.UUID],
    file_id: uuid.UUID,
    kind: ImportFile[ColumnT],
) -> tuple[StoredFile, Sheet[ColumnT]]:
    """The caller's own upload of this kind, read. `uploader` is the organization and the user."""
    organization_id, user_id = uploader
    file = await own_upload(
        session, organization_id, file_id, purpose=kind.purpose, uploaded_by=user_id
    )
    if file.size_bytes > MAX_BYTES:
        issues = Issues()
        issues.add(kind.too_large, max=kind.rules.max_rows)
        return file, Sheet([], issues)
    return file, read_sheet(await read_bytes(storage, file), kind.rules)


async def rehearse[ResultT](
    session: AsyncSession, add: Callable[[], Awaitable[ResultT]]
) -> ResultT:
    """What adding the rows would come to, all of it taken back."""
    attempt = await session.begin_nested()
    try:
        return await add()
    finally:
        await attempt.rollback()


def by_row(groups: Iterable[Issues]) -> list[Issue]:
    """Every issue, the whole file's first."""
    return sorted((issue for group in groups for issue in group), key=lambda each: each.line or 0)
