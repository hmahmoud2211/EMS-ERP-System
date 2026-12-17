"""What comes with an announcement (D-092, D-111): whoever reads it may open it."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.modules.communication.models import Announcement
from app.modules.communication.permissions import MODULE_ID
from app.modules.communication.services.access import AnnouncementAccess
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.files.kinds import ATTACHMENTS, FilePurpose

ATTACHMENT: Final = FilePurpose(f"{MODULE_ID}.attachment", ATTACHMENTS)


class AnnouncementReader:
    """The announcement's `MayRead`."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(self, session: AsyncSession, member: Member, record_id: uuid.UUID) -> bool:
        access = AnnouncementAccess(session, self.registry, member, datetime.now(UTC))
        announcements = RecordRepository(session, Announcement, member.organization_id)
        return await announcements.any(Announcement.id == record_id, await access.visible())
