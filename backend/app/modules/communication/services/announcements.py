"""Writing, publishing, and withdrawing announcements (D-111).

A draft is for nobody yet. Publishing tells its audience, once: a published one can still be
corrected, but not given to others, and one that was withdrawn is not published again.
"""

import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any, Final
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.communication.enums import ANNOUNCEMENT, AnnouncementStatus
from app.modules.communication.events import PUBLISHED, AnnouncementPublished
from app.modules.communication.exceptions import CommunicationError, communication_error
from app.modules.communication.models import Announcement
from app.modules.communication.schemas.announcements import AnnouncementCreate, AnnouncementUpdate
from app.modules.communication.services.access import AnnouncementAccess
from app.modules.communication.services.files import ATTACHMENT
from app.modules.organizations.interface import Department, Organization, find_all
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.files.attachments import release
from app.shared.services.files.papers import file_owner, take_files
from app.shared.services.outbox import emit
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import ReferenceCheck, apply, ensure_named, found, merged
from app.shared.services.versioning import ensure_version

_LANGUAGES: Final = ("en", "ar")


class AnnouncementService:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: AccessContext, now: datetime
    ) -> None:
        self.session = session
        self.now = now
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.access = AnnouncementAccess(session, registry, caller, now)
        self.announcements = RecordRepository(session, Announcement, caller.organization_id)

    async def page(self, query: ListQuery) -> Page[Announcement]:
        return await self._page(await self.access.readable(), query)

    async def managed_page(self, query: ListQuery) -> Page[Announcement]:
        return await self._page(await self.access.managed(), query)

    async def _page(self, seen: ColumnElement[bool], query: ListQuery) -> Page[Announcement]:
        return await paginate(self.session, self.announcements.scoped(seen), query)

    async def get(self, announcement_id: uuid.UUID) -> Announcement:
        visible = await self.access.visible()
        return found(await self.announcements.one(Announcement.id == announcement_id, visible))

    async def create(self, payload: AnnouncementCreate) -> Announcement:
        values = payload.model_dump(exclude={"file_ids"})
        _check_texts(values)
        await self._check_audience(values["department_id"])
        announcement = Announcement(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            status=AnnouncementStatus.DRAFT,
            **values,
        )
        self.session.add(announcement)
        await self._take(announcement, payload.file_ids)
        return await self._committed(announcement)

    async def update(self, announcement_id: uuid.UUID, payload: AnnouncementUpdate) -> Announcement:
        announcement = await self._to_change(announcement_id, payload.version)
        if announcement.status == AnnouncementStatus.WITHDRAWN:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        changes = payload.changes()
        changes.pop("file_ids", None)
        _check_texts(merged(announcement, changes, *_texts()))
        department_id = changes.get("department_id", announcement.department_id)
        if department_id != announcement.department_id:
            if announcement.status != AnnouncementStatus.DRAFT:
                raise communication_error(CommunicationError.AUDIENCE_TOLD)
            await self._check_audience(department_id)
        apply(announcement, changes)
        if payload.file_ids is not None:
            await self._take(announcement, payload.file_ids)
        announcement.updated_at = self.now  # Its files are rows of their own.
        return await self._committed(announcement)

    async def publish(self, announcement_id: uuid.UUID, version: int) -> Announcement:
        announcement = await self._to_change(announcement_id, version)
        status = ANNOUNCEMENT.target("publish", announcement.status)
        organization = await self.session.get_one(Organization, self.organization_id)
        today = self.now.astimezone(ZoneInfo(organization.timezone)).date()
        if announcement.expires_on is not None and announcement.expires_on < today:
            raise communication_error(CommunicationError.EXPIRED)
        announcement.status = status
        announcement.published_at, announcement.published_by_id = self.now, self.user_id
        await emit(
            self.session,
            PUBLISHED,
            AnnouncementPublished(announcement_id=announcement.id),
            aggregate_id=announcement.id,
            organization_id=self.organization_id,
        )
        return await self._committed(announcement)

    async def withdraw(self, announcement_id: uuid.UUID, version: int) -> Announcement:
        announcement = await self._to_change(announcement_id, version)
        announcement.status = ANNOUNCEMENT.target("withdraw", announcement.status)
        return await self._committed(announcement)

    async def delete(self, announcement_id: uuid.UUID) -> None:
        """Only a draft: what people were told stays on record."""
        announcement = await self._to_change(announcement_id, None)
        if announcement.status != AnnouncementStatus.DRAFT:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        await release(self.session, file_owner(announcement))
        await self.session.delete(announcement)
        await self.session.commit()

    async def _to_change(self, announcement_id: uuid.UUID, version: int | None) -> Announcement:
        """`403` for one the caller reads but may not write."""
        await self.get(announcement_id)
        announcement = found(await self.announcements.get(announcement_id, lock=True))
        if not await self.access.covers(announcement.department_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(announcement.version, version)
        return announcement

    async def _check_audience(self, department_id: uuid.UUID | None) -> None:
        if department_id is not None:
            references = ReferenceCheck()
            departments = await find_all(
                self.session, self.organization_id, Department, [department_id]
            )
            references.check("department_id", departments.get(department_id))
            references.raise_if_any()
        if not await self.access.covers(department_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def _take(self, announcement: Announcement, file_ids: Collection[uuid.UUID]) -> None:
        await self.session.flush()
        await take_files(
            self.session,
            announcement,
            "file_ids",
            file_ids,
            purpose=ATTACHMENT,
            uploaded_by=self.user_id,
        )

    async def _committed(self, announcement: Announcement) -> Announcement:
        await self.session.commit()
        await self.session.refresh(announcement)
        return announcement


def _texts() -> list[str]:
    return [f"{part}_{language}" for language in _LANGUAGES for part in ("title", "body")]


def _check_texts(values: dict[str, Any]) -> None:
    """In one language at least, and each with both its title and its body."""
    ensure_named(values, "title_en", "title_ar")
    details = [
        field_detail(name, FieldErrorCode.REQUIRED)
        for language in _LANGUAGES
        for name, other in (
            (f"title_{language}", f"body_{language}"),
            (f"body_{language}", f"title_{language}"),
        )
        if values[name] is None and values[other] is not None
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
