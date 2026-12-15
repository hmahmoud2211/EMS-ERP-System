"""Queries of notifications, their deliveries, and the choices that decide them (Rule §11).

Every read of a user's notifications filters by the organization and the recipient first.
"""

import uuid
from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.enums import Channel
from app.modules.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationPreference,
    NotificationTypeSetting,
)
from app.shared.services.query import FieldType, FilterField, ListQuery, QuerySpec, SortField
from app.shared.services.query.pagination import Page, paginate

# Newest first. After a reconnect the app asks for `created_at__gt` (API_CONVENTIONS §14).
NOTIFICATION_SPEC = QuerySpec(
    tiebreaker=Notification.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("read_at", Notification.read_at, FieldType.DATETIME, nullable=True),
        FilterField("created_at", Notification.created_at, FieldType.DATETIME),
        FilterField("type_code", Notification.type_code, FieldType.STRING),
    ),
    sorts=(SortField("created_at", Notification.created_at, FieldType.DATETIME),),
)


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def page(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, query: ListQuery
    ) -> Page[Notification]:
        statement = select(Notification).where(
            Notification.organization_id == organization_id,
            Notification.recipient_user_id == user_id,
        )
        return await paginate(self.session, statement, query)

    async def get(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, notification_id: uuid.UUID
    ) -> Notification | None:
        statement = select(Notification).where(
            Notification.organization_id == organization_id,
            Notification.recipient_user_id == user_id,
            Notification.id == notification_id,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def unread_count(self, organization_id: uuid.UUID, user_id: uuid.UUID) -> int:
        statement = select(func.count()).where(
            Notification.organization_id == organization_id,
            Notification.recipient_user_id == user_id,
            Notification.read_at.is_(None),
        )
        return (await self.session.execute(statement)).scalar_one()

    async def mark_all_read(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, now: datetime
    ) -> int:
        statement = (
            update(Notification)
            .where(
                Notification.organization_id == organization_id,
                Notification.recipient_user_id == user_id,
                Notification.read_at.is_(None),
            )
            .values(read_at=now)
            .returning(Notification.id)
        )
        return len((await self.session.execute(statement)).all())

    async def add(self, rows: Sequence[dict[str, Any]]) -> dict[uuid.UUID, uuid.UUID]:
        """Inserts the notifications that don't exist yet; returns `{recipient: id}` of those."""
        if not rows:
            return {}
        statement = (
            insert(Notification)
            .values(list(rows))
            .on_conflict_do_nothing(
                constraint="uq_notifications_event_id_type_code_recipient_user_id"
            )
            .returning(Notification.recipient_user_id, Notification.id)
        )
        return {row[0]: row[1] for row in (await self.session.execute(statement)).all()}

    async def add_deliveries(self, rows: Sequence[dict[str, Any]]) -> None:
        if rows:
            await self.session.execute(insert(NotificationDelivery).values(list(rows)))

    async def type_setting(
        self, organization_id: uuid.UUID, type_code: str
    ) -> NotificationTypeSetting | None:
        statement = select(NotificationTypeSetting).where(
            NotificationTypeSetting.organization_id == organization_id,
            NotificationTypeSetting.type_code == type_code,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def type_settings(self, organization_id: uuid.UUID) -> dict[str, NotificationTypeSetting]:
        statement = select(NotificationTypeSetting).where(
            NotificationTypeSetting.organization_id == organization_id
        )
        return {row.type_code: row for row in (await self.session.execute(statement)).scalars()}

    async def choices(
        self, user_ids: Collection[uuid.UUID], type_codes: Collection[str] | None = None
    ) -> dict[tuple[uuid.UUID, str, Channel], bool]:
        """The users' saved choices: `(user, type, channel) -> on`. A missing one means on."""
        if not user_ids:
            return {}
        statement = select(NotificationPreference).where(
            NotificationPreference.user_id.in_(user_ids)
        )
        if type_codes is not None:
            statement = statement.where(NotificationPreference.type_code.in_(type_codes))
        rows = (await self.session.execute(statement)).scalars()
        return {(row.user_id, row.type_code, Channel(row.channel)): row.enabled for row in rows}
