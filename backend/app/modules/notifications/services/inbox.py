"""A user's own notifications in the active organization: the list, the unread count, and reading.

Reading changes only `read_at`, so it needs no `version`: marking twice is harmless.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Member
from app.core.request_context import locale_var
from app.modules.notifications.models import Notification
from app.modules.notifications.repositories.notifications import NotificationRepository
from app.modules.notifications.schemas.notifications import NotificationRead
from app.modules.notifications.services import rendering
from app.shared.services.notification_types import NotificationRegistry, Priority
from app.shared.services.query import ListQuery
from app.shared.services.query.pagination import Page


@dataclass(frozen=True)
class InboxService:
    session: AsyncSession
    member: Member
    types: NotificationRegistry

    @property
    def _repository(self) -> NotificationRepository:
        return NotificationRepository(self.session)

    @property
    def _owner(self) -> tuple[uuid.UUID, uuid.UUID]:
        return self.member.organization_id, self.member.principal.user_id

    async def page(self, query: ListQuery) -> Page[NotificationRead]:
        found = await self._repository.page(*self._owner, query)
        items = [self.read_model(row) for row in found.items]
        return Page(items, found.limit, found.has_more, found.next_cursor, found.total)

    async def unread(self) -> int:
        return await self._repository.unread_count(*self._owner)

    async def mark_read(self, notification_id: uuid.UUID) -> NotificationRead:
        """Someone else's notification looks missing (`404`)."""
        row = await self._repository.get(*self._owner, notification_id)
        if row is None:
            raise AppError(ErrorCode.NOT_FOUND)
        if row.read_at is None:
            row.read_at = datetime.now(UTC)
            await self.session.commit()
        return self.read_model(row)

    async def mark_all_read(self) -> int:
        marked = await self._repository.mark_all_read(*self._owner, datetime.now(UTC))
        await self.session.commit()
        return marked

    def read_model(self, row: Notification) -> NotificationRead:
        locale = locale_var.get()
        return NotificationRead(
            id=row.id,
            type_code=row.type_code,
            title=rendering.title(self.types, row.type_code, locale, row.params),
            body=rendering.body(self.types, row.type_code, locale, row.params),
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            link=row.link,
            priority=Priority(row.priority),
            read_at=row.read_at,
            created_at=row.created_at,
        )
