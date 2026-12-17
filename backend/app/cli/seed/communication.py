"""A synthetic announcement to the whole organization (D-111)."""

from datetime import UTC, datetime
from typing import Final

from sqlalchemy import exists, select

from app.cli.seed.seeding import Seeding
from app.modules.communication.models import Announcement
from app.modules.communication.permissions import PUBLISH
from app.modules.communication.schemas.announcements import AnnouncementCreate
from app.modules.communication.services.announcements import AnnouncementService

WELCOME: Final = {
    "title_en": "Synthetic welcome",
    "title_ar": "ترحيب تجريبي",
    "body_en": "This organization is synthetic: its people, records, and numbers are made up.",
    "body_ar": "هذه مؤسسة تجريبية: موظفوها وسجلاتها وأرقامها كلها غير حقيقية.",
}


async def seed_communication(seeding: Seeding) -> None:
    """Only while there is no announcement at all."""
    has_one = exists().where(Announcement.organization_id == seeding.organization_id)
    if (await seeding.session.execute(select(has_one))).scalar_one():
        return
    service = AnnouncementService(
        seeding.session, seeding.runtime.registry, seeding.access(PUBLISH), datetime.now(UTC)
    )
    draft = await service.create(AnnouncementCreate.model_validate(WELCOME))
    await service.publish(draft.id, draft.version)
    seeding.created["announcements"] += 1
