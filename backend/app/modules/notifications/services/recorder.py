"""The notification sink: what an event's notification types describe becomes notifications (D-091).

It runs as an outbox handler, inside the dispatcher's transaction, so it must be safe to run again:
a notification exists at most once per event, type, and recipient, and a second run adds nothing.
Recipients must be active accounts that belong to the event's organization. Nothing is recorded
while the module is off there, or for a type the organization turned off. Each new notification
gets a pending delivery per channel the user receives it on, and a live message after the commit.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.permissions import MODULE_ID
from app.modules.notifications.repositories.notifications import NotificationRepository
from app.modules.notifications.services.policy import TypeSettings, open_channels, user_channels
from app.modules.users.interface import contacts
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.live import LiveMessage, publish_after_commit
from app.shared.services.membership import Memberships
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event

CREATED = "notification.created"


@dataclass(frozen=True)
class NotificationRecorder:
    registry: ModuleRegistry

    async def __call__(
        self, session: AsyncSession, event: Event[Any], types: Sequence[NotificationType[Any]]
    ) -> None:
        organization_id = event.organization_id
        if organization_id is None:
            return
        source = ConfigurationSource(
            self.registry.feature_flags, self.registry.configuration_reader
        )
        configuration = await source.for_organization(session, organization_id)
        if not configuration.module_enabled(MODULE_ID):
            return
        repository = NotificationRepository(session)
        for kind in types:
            settings = TypeSettings.of(
                kind, await repository.type_setting(organization_id, kind.code)
            )
            if not settings.enabled:
                continue
            message = await kind.describe(session, event)
            if message is None:
                continue
            recipients = await self._recipients(session, organization_id, message)
            created = await repository.add(
                [_row(event, kind, message, organization_id, user_id) for user_id in recipients]
            )
            open_to_all = open_channels(settings, configuration)
            chosen = await repository.choices(created, [kind.code]) if open_to_all else {}
            deliveries = []
            for user_id, notification_id in created.items():
                mine = {channel: on for (user, _, channel), on in chosen.items() if user == user_id}
                deliveries += [
                    {"notification_id": notification_id, "channel": channel.value}
                    for channel in user_channels(kind, open_to_all, mine)
                ]
            await repository.add_deliveries(deliveries)
            for user_id, notification_id in created.items():
                data = {"notification_id": str(notification_id), "type_code": kind.code}
                publish_after_commit(session, LiveMessage(user_id, organization_id, CREATED, data))

    async def _recipients(
        self, session: AsyncSession, organization_id: uuid.UUID, message: NotificationMessage
    ) -> list[uuid.UUID]:
        if not message.recipient_user_ids:
            return []
        memberships = Memberships(
            tuple(self.registry.membership_queries), self.registry.placement_provider
        )
        members = await memberships.members_among(
            session, organization_id, message.recipient_user_ids
        )
        return sorted(await contacts(session, members))


def _row(
    event: Event[Any],
    kind: NotificationType[Any],
    message: NotificationMessage,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> dict[str, Any]:
    return {
        "id": uuid.uuid7(),
        "organization_id": organization_id,
        "recipient_user_id": user_id,
        "event_id": event.id,
        "type_code": kind.code,
        "params": dict(message.params),
        "entity_type": message.entity_type,
        "entity_id": message.entity_id,
        "link": kind.link_for(message),
        "priority": kind.priority.value,
    }
