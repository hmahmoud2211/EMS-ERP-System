"""Builds the read models of announcements, with a fixed number of queries per page (D-111)."""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.models import Announcement
from app.modules.communication.schemas.announcements import AnnouncementListItem, AnnouncementRead
from app.modules.communication.services.access import AnnouncementAccess
from app.modules.organizations.interface import Department, DepartmentSummary, find_all
from app.modules.users.interface import user_summaries
from app.shared.schemas.files import FileRead
from app.shared.services.files.attachments import files_of
from app.shared.services.files.papers import file_owner


async def list_items(
    session: AsyncSession, organization_id: uuid.UUID, announcements: Collection[Announcement]
) -> list[AnnouncementListItem]:
    ids = {each.department_id for each in announcements if each.department_id is not None}
    departments = await find_all(session, organization_id, Department, ids)
    items = []
    for each in announcements:
        department = departments.get(each.department_id) if each.department_id else None
        items.append(
            AnnouncementListItem(
                id=each.id,
                title_en=each.title_en,
                title_ar=each.title_ar,
                department=DepartmentSummary.model_validate(department) if department else None,
                status=AnnouncementStatus(each.status),
                published_at=each.published_at,
                expires_on=each.expires_on,
                version=each.version,
                created_at=each.created_at,
                updated_at=each.updated_at,
            )
        )
    return items


async def read(
    session: AsyncSession, access: AnnouncementAccess, announcement: Announcement
) -> AnnouncementRead:
    [item] = await list_items(session, announcement.organization_id, [announcement])
    publisher = announcement.published_by_id
    people = await user_summaries(session, {publisher} if publisher else set())
    files = await files_of(session, file_owner(announcement))
    return AnnouncementRead(
        **item.model_dump(),
        body_en=announcement.body_en,
        body_ar=announcement.body_ar,
        published_by=people.get(publisher) if publisher else None,
        files=[FileRead.model_validate(file) for file in files],
        can_manage=await access.covers(announcement.department_id),
    )
