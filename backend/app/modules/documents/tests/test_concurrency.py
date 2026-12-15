"""Races, with real commits on separate connections (D-092).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.documents.enums import RetentionAction
from app.modules.documents.models import Document, DocumentFolder, DocumentVersion
from app.modules.documents.permissions import FOLDERS_MANAGE
from app.modules.documents.schemas.documents import VersionCreate
from app.modules.documents.schemas.folders import FolderUpdate
from app.modules.documents.services.access import DocumentAccess
from app.modules.documents.services.folders import FolderService
from app.modules.documents.services.retention import apply_retention
from app.modules.documents.services.versions import VersionService
from app.modules.documents.tests.support import Library
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    owner: Person
    document_id: uuid.UUID
    files: tuple[uuid.UUID, uuid.UUID]
    folders: tuple[uuid.UUID, uuid.UUID]

    def access(self) -> AccessContext:
        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant(FOLDERS_MANAGE, DataScope.ORGANIZATION)
        return AccessContext(Principal(self.owner.user_id), self.organization_id, grant, everything)


@pytest.fixture
async def race(db_engine: AsyncEngine, registry: ModuleRegistry) -> AsyncIterator[Race]:
    """A document under an ended policy, two free uploads, and two folders, committed."""
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        library = Library(setup, Staff(setup, factories, org), GrantTable())
        owner = await library.person()
        policy_id = await library.policy(RetentionAction.ARCHIVE, days=1)
        document_id = await library.document(owner, retention_policy_id=policy_id)
        files = (await library.upload(owner), await library.upload(owner))
        folders = (await library.folder("First"), await library.folder("Second"))
        await setup.commit()
    try:
        yield Race(sessions, registry, org.organization_id, owner, document_id, files, folders)
    finally:
        await purge(sessions, org.organization_id, [org.user_id, owner.user_id])


async def outcomes(*attempts: Coroutine[Any, Any, None]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_two_moves_never_make_a_loop(race: Race) -> None:
    """Each alone is fine; together they would cut both folders off from the tree."""

    async def move(folder_id: uuid.UUID, into: uuid.UUID) -> None:
        async with race.sessions() as session:
            access = DocumentAccess(session, race.registry, race.access())
            payload = FolderUpdate(version=1, parent_id=into)
            await FolderService(session, access).update(folder_id, payload)

    first, second = race.folders
    assert await outcomes(move(first, second), move(second, first)) == ["done", "validation_error"]
    async with race.sessions() as session:
        parents = select(DocumentFolder.parent_id).where(DocumentFolder.id.in_(race.folders))
        assert sorted((await session.execute(parents)).scalars(), key=str).count(None) == 1


async def test_two_new_versions_never_share_a_number(race: Race) -> None:
    async def add(file_id: uuid.UUID) -> None:
        async with race.sessions() as session:
            service = VersionService(session, race.registry, race.access())
            await service.add(race.document_id, VersionCreate(version=1, file_id=file_id))

    assert await outcomes(*(add(file_id) for file_id in race.files)) == ["done", "version_conflict"]
    async with race.sessions() as session:
        numbers = select(DocumentVersion.version_no).where(
            DocumentVersion.document_id == race.document_id
        )
        assert sorted((await session.execute(numbers)).scalars()) == [1, 2]


async def test_the_retention_job_skips_a_document_somebody_is_changing(
    race: Race, settings: Settings
) -> None:
    context = JobContext(race.sessions, race.registry, settings)
    due = datetime.now(UTC) + timedelta(days=2)
    async with race.sessions() as editor:
        statement = select(Document).where(Document.id == race.document_id).with_for_update()
        document = (await editor.execute(statement)).scalar_one()
        assert await apply_retention(context, due) == 0
        document.title = "Changed meanwhile"
        await editor.commit()
    assert await apply_retention(context, due) == 1
    async with race.sessions() as session:
        document = await session.get_one(Document, race.document_id)
        assert (document.title, document.status) == ("Changed meanwhile", "archived")
