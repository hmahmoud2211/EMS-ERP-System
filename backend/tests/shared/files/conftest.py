"""A desk for file tests: one organization, two people, and one module that owns files."""

import uuid
from dataclasses import dataclass, field

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import Member
from app.core.security import Principal
from app.integrations.object_storage import ObjectStorage
from app.main import build_registry
from app.modules.organizations.tests.factories import OrganizationFactory
from app.modules.users.tests.factories import UserFactory
from app.shared.models.audit import SecurityEvent
from app.shared.models.files import StoredFile
from app.shared.services.files.attachments import FileOwner
from app.shared.services.files.downloads import FileDownloads
from app.shared.services.files.kinds import ATTACHMENTS, DRAWINGS, FilePurpose
from app.shared.services.files.registry import FileRegistry
from app.shared.services.files.uploads import FileUploads, Upload
from app.shared.services.jobs import JobContext
from tests.support.files import PDF, PDF_BYTES
from tests.support.jobs import job_sessions

PURPOSE = "probes.attachment"
OTHER_PURPOSE = "probes.drawing"
RECORD = "probes.record"


@dataclass
class FileDesk:
    session: AsyncSession
    storage: ObjectStorage
    settings: Settings
    organization_id: uuid.UUID
    user_id: uuid.UUID
    other_id: uuid.UUID
    # The records each user may read.
    readable: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)
    registry: FileRegistry = field(default_factory=FileRegistry)

    def uploads(self, user_id: uuid.UUID | None = None, *, scan: bool = False) -> FileUploads:
        return FileUploads(
            self.session,
            self.storage,
            self.registry,
            self.settings,
            self.organization_id,
            user_id or self.user_id,
            scan,
        )

    def downloads(
        self, user_id: uuid.UUID | None = None, organization_id: uuid.UUID | None = None
    ) -> FileDownloads:
        member = Member(
            Principal(user_id=user_id or self.user_id), organization_id or self.organization_id
        )
        return FileDownloads(self.session, self.storage, self.registry, member)

    async def started(
        self, content: bytes = PDF_BYTES, name: str = "Report.pdf", content_type: str = PDF
    ) -> Upload:
        """An upload whose bytes have reached the quarantine."""
        upload = await self.uploads().start(PURPOSE, name, content_type, len(content))
        await send(upload, content)
        return upload

    async def stored(
        self,
        content: bytes = PDF_BYTES,
        name: str = "Report.pdf",
        content_type: str = PDF,
        *,
        scan: bool = False,
    ) -> StoredFile:
        upload = await self.started(content, name, content_type)
        return await self.uploads(scan=scan).complete(upload.file.id)

    def owner(self, entity_id: uuid.UUID | None = None) -> FileOwner:
        return FileOwner(self.organization_id, RECORD, entity_id or uuid.uuid7())

    async def security_events(self) -> list[SecurityEvent]:
        statement = select(SecurityEvent).where(
            SecurityEvent.organization_id == self.organization_id
        )
        return list((await self.session.execute(statement)).scalars())

    def jobs(self, **settings: object) -> JobContext:
        changed = self.settings.model_copy(update=settings)
        return JobContext(job_sessions(self.session), build_registry(module_ids=()), changed)


async def send(upload: Upload, content: bytes) -> None:
    async with httpx.AsyncClient() as client:
        response = await client.put(upload.url, content=content, headers=upload.headers)
    assert response.status_code == 200


@pytest.fixture
async def desk(settings: Settings, storage: ObjectStorage, db_session: AsyncSession) -> FileDesk:
    organization = await OrganizationFactory().create(db_session)
    users = UserFactory()
    user, other = await users.create(db_session), await users.create(db_session)
    await db_session.commit()
    made = FileDesk(db_session, storage, settings, organization.id, user.id, other.id)

    async def may_read(_: AsyncSession, member: Member, entity_id: uuid.UUID) -> bool:
        return entity_id in made.readable.get(member.principal.user_id, set())

    made.registry.add_purposes(
        "probes", FilePurpose(PURPOSE, ATTACHMENTS), FilePurpose(OTHER_PURPOSE, DRAWINGS)
    )
    made.registry.add_owner("probes", RECORD, may_read)
    return made
