"""Folders (D-092): a tree at most `MAX_DEPTH` levels deep, whose levels never fall on the way
down.

The tree is the whole organization's, so changing it needs an organization-wide grant. Changes run
one at a time, since "no loops" and "never less confidential than its parent" depend on several rows
at once.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.documents.enums import Confidentiality
from app.modules.documents.models import DocumentFolder
from app.modules.documents.models.folders import UNIQUE_NAME
from app.modules.documents.repositories.folders import FolderRepository
from app.modules.documents.schemas.folders import (
    FolderCreate,
    FolderListItem,
    FolderRead,
    FolderSummary,
    FolderUpdate,
)
from app.modules.documents.services.access import DocumentAccess
from app.shared.registries import ModuleRegistry
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, found, organization_wide_scope
from app.shared.services.versioning import ensure_version

MAX_DEPTH: Final = 10
_FIELDS: Final = {UNIQUE_NAME: "name"}


def _refused(field: str, code: FieldErrorCode, message: str | None = None) -> AppError:
    key = f"errors.documents.{message}" if message else None
    return AppError(
        ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code, message_key=key)]
    )


class FolderService:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: AccessContext
    ) -> None:
        self.session = session
        self.caller = caller
        self.access = DocumentAccess(session, registry, caller)
        self.organization_id = caller.organization_id

    async def _visible(self) -> FolderRepository:
        levels = await self.access.levels()
        return FolderRepository(self.session, self.organization_id, levels)

    async def page(self, query: ListQuery) -> Page[DocumentFolder]:
        return await (await self._visible()).page(query)

    async def get(self, folder_id: uuid.UUID) -> DocumentFolder:
        return found(await (await self._visible()).folder(folder_id))

    async def read(self, folder: DocumentFolder) -> FolderRead:
        """With its ancestors, which are never more confidential than it is."""
        repository = FolderRepository(self.session, self.organization_id)
        *above, _ = await repository.lineage(folder.id)
        return FolderRead(
            **FolderListItem.model_validate(folder).model_dump(),
            ancestors=[FolderSummary.model_validate(each) for each in above],
        )

    async def _start_change(self) -> None:
        organization_wide_scope(self.caller)
        await lock_for_transaction(self.session, "documents.folders", self.organization_id)

    async def create(self, payload: FolderCreate) -> DocumentFolder:
        await self._start_change()
        await self._check_place(None, payload.parent_id, payload.confidentiality)
        folder = DocumentFolder(
            id=uuid.uuid7(), organization_id=self.organization_id, **payload.model_dump()
        )
        async with guarded_write(self.session, _FIELDS):
            FolderRepository(self.session, self.organization_id).add(folder)
        await self.session.commit()
        return folder

    async def update(self, folder_id: uuid.UUID, payload: FolderUpdate) -> DocumentFolder:
        await self._start_change()
        folder = await self.get(folder_id)
        ensure_version(folder.version, payload.version)
        changes = payload.changes()
        level = Confidentiality(changes.get("confidentiality", folder.confidentiality))
        if {"parent_id", "confidentiality"} & changes.keys():
            parent_id = changes.get("parent_id", folder.parent_id)
            await self._check_place(folder, parent_id, level)
        async with guarded_write(self.session, _FIELDS):
            apply(folder, changes)
            for inside, _ in await self._inside(folder):
                if Confidentiality(inside.confidentiality).rank < level.rank:
                    inside.confidentiality = level
        await self.session.commit()
        await self.session.refresh(folder)
        return folder

    async def delete(self, folder_id: uuid.UUID) -> None:
        """Only an empty folder: `409 record_in_use` otherwise."""
        await self._start_change()
        await delete_unreferenced(self.session, await self.get(folder_id))
        await self.session.commit()

    async def _inside(self, folder: DocumentFolder | None) -> list[tuple[DocumentFolder, int]]:
        if folder is None:
            return []
        return await FolderRepository(self.session, self.organization_id).below(folder.id)

    async def _check_place(
        self, folder: DocumentFolder | None, parent_id: uuid.UUID | None, level: Confidentiality
    ) -> None:
        """The new or moved folder fits under the parent, and the caller may see its level."""
        if level not in await self.access.levels():
            raise _refused("confidentiality", FieldErrorCode.INVALID_CHOICE, "folder_level_unseen")
        if parent_id is None:
            return
        visible = await self._visible()
        parent = await visible.folder(parent_id)
        if parent is None:
            raise _refused("parent_id", FieldErrorCode.INVALID_REFERENCE)
        lineage = await visible.lineage(parent_id)
        if folder is not None and folder.id in {each.id for each in lineage}:
            raise _refused("parent_id", FieldErrorCode.INVALID_CHOICE, "folder_loop")
        height = 1 + max((depth for _, depth in await self._inside(folder)), default=0)
        if len(lineage) + height > MAX_DEPTH:
            raise _refused("parent_id", FieldErrorCode.OUT_OF_RANGE, "folder_too_deep")
        if level.rank < Confidentiality(parent.confidentiality).rank:
            raise _refused("confidentiality", FieldErrorCode.INVALID_CHOICE, "folder_level_low")
