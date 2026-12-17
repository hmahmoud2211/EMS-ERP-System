"""Whom communication tells (D-091, D-111): those an announcement is for, once it is published.

The app's text has its title. Push and email have neither it nor what it says, and email is off
until somebody turns it on: an announcement is read in the app.
"""

from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.events import PUBLISHED, AnnouncementPublished
from app.modules.communication.models import ANNOUNCEMENT_TYPE, Announcement
from app.modules.employees.interface import accounts_in
from app.modules.organizations.interface import Department
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event


async def _tell_audience(
    session: AsyncSession, event: Event[AnnouncementPublished]
) -> NotificationMessage | None:
    """Unless it was withdrawn meanwhile. Whoever published it knows."""
    organization_id = event.organization_id
    if organization_id is None:
        return None
    announcements = RecordRepository(session, Announcement, organization_id)
    announcement = await announcements.get(event.payload.announcement_id)
    if announcement is None or announcement.status != AnnouncementStatus.PUBLISHED:
        return None
    path = None
    if announcement.department_id is not None:
        path = (await session.get_one(Department, announcement.department_id)).path
    audience = await accounts_in(session, organization_id, path)
    # Each language's text has the title in that language, or else in the other.
    english, arabic = announcement.title_en, announcement.title_ar
    return NotificationMessage(
        recipient_user_ids=audience - {announcement.published_by_id},
        entity_type=ANNOUNCEMENT_TYPE,
        entity_id=announcement.id,
        params={"title_en": english or arabic or "", "title_ar": arabic or english or ""},
    )


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType(
        "communication.announcement_published",
        PUBLISHED,
        _tell_audience,
        link="/communication/{id}",
        email=False,
    ),
)
