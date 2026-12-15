"""Test support for notifications: synthetic types and events, members, and the switches.

Each synthetic type describes whatever its event says, so a test chooses the recipients. They have
no texts of their own, so they read as the module's plain notification; tests of texts use the
approval types (D-091).
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.resources import AppResources
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.notifications.enums import Channel
from app.modules.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationPreference,
    NotificationTypeSetting,
)
from app.modules.users.interface import User
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration
from app.shared.services.notification_types import (
    NotificationMessage,
    NotificationType,
    Priority,
)
from app.shared.services.outbox import Event, EventType, emit
from tests.support.access import Caller

MODULES: Final = (
    "users",
    "organizations",
    "employees",
    "access",
    "settings",
    "approvals",
    "notifications",
)
# A value only the app may show: it must never reach an email, a push, or a live message.
REFERENCE: Final = "SYN-REFERENCE-77"


class Noted(BaseModel):
    recipients: list[uuid.UUID]
    record_id: uuid.UUID | None = None


async def _describe(_: AsyncSession, event: Event[Noted]) -> NotificationMessage:
    return NotificationMessage(
        frozenset(event.payload.recipients),
        entity_type="tests.widget",
        entity_id=event.payload.record_id,
        params={"reference": REFERENCE},
    )


async def _nothing(_: AsyncSession, __: Event[Noted]) -> None:
    return None


async def _fail(_: AsyncSession, __: Event[Noted]) -> NotificationMessage:
    msg = "synthetic failure"
    raise RuntimeError(msg)


def _event(name: str) -> EventType[Noted]:
    return EventType(f"notifications.{name}.noted", Noted)


def _type(name: str, event: EventType[Noted], describe: Any = _describe, **options: Any) -> Any:
    return NotificationType(f"notifications.test_{name}", event, describe, **options)


PLAIN_EVENT, MANDATORY_EVENT, QUIET_EVENT = _event("plain"), _event("mandatory"), _event("quiet")
SILENT_EVENT, BROKEN_EVENT = _event("silent"), _event("broken")
PLAIN: Final = _type("plain", PLAIN_EVENT, link="/widgets/{id}")
MANDATORY: Final = _type("mandatory", MANDATORY_EVENT, mandatory=True, priority=Priority.HIGH)
QUIET: Final = _type("quiet", QUIET_EVENT, email=False, push=False)
SILENT: Final = _type("silent", SILENT_EVENT, _nothing)
# The second type of its event fails after the first one recorded.
BEFORE_BROKEN: Final = _type("before_broken", BROKEN_EVENT)
BROKEN: Final = _type("broken", BROKEN_EVENT, _fail)
TYPES: Final = (PLAIN, MANDATORY, QUIET, SILENT, BEFORE_BROKEN, BROKEN)
EVENTS: Final = (PLAIN_EVENT, MANDATORY_EVENT, QUIET_EVENT, SILENT_EVENT, BROKEN_EVENT)


@dataclass
class Switches:
    """The flags in effect, and the organizations that switched the module off."""

    flags: dict[str, bool] = field(
        default_factory=lambda: {
            "module.notifications": True,
            "module.approvals": True,
            "notifications.email": True,
            "notifications.push": False,
        }
    )
    off: set[uuid.UUID] = field(default_factory=set)

    async def read(
        self, _: AsyncSession, __: AppResources | None, organization_id: uuid.UUID | None
    ) -> Configuration:
        disabled = {"notifications"} if organization_id in self.off else set()
        return Configuration(self.flags, frozenset(disabled))


def extend_with(switches: Switches) -> Callable[[ModuleRegistry], None]:
    def extend(registry: ModuleRegistry) -> None:
        registry.events.add_types("notifications", *EVENTS)
        registry.add_notification_types("notifications", *TYPES)
        registry.configuration_reader = switches.read

    return extend


@dataclass
class Members:
    """Creates members of one organization: synthetic accounts linked to employee records. They
    are committed, because a request rolls back whatever the test left uncommitted."""

    session: AsyncSession
    factories: AccessFactories
    records: AccessRecords

    @property
    def organization_id(self) -> uuid.UUID:
        return self.records.organization_id

    async def user(self, **account: Any) -> User:
        user = await self.factories.users.create(self.session, **account)
        await self.factories.employees.placed_in(self.session, self.records, user_id=user.id)
        await self.session.commit()
        return user

    async def caller(self, **account: Any) -> Caller:
        return Caller((await self.user(**account)).id, self.organization_id)


async def note(
    session: AsyncSession,
    organization_id: uuid.UUID | None,
    *recipients: uuid.UUID,
    event_type: EventType[Noted] = PLAIN_EVENT,
    record_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Emits an event whose type tells `recipients`; returns the event's id."""
    return await emit(
        session,
        event_type,
        Noted(recipients=list(recipients), record_id=record_id),
        aggregate_id=uuid.uuid7(),
        organization_id=organization_id,
    )


@dataclass(frozen=True)
class Made:
    """A stored notification. Tests keep this, not the ORM object, across requests."""

    id: uuid.UUID
    created_at: datetime


async def notification(
    session: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    channels: tuple[Channel, ...] = (),
    **values: Any,
) -> Made:
    """A recorded notification, with a pending delivery on each of `channels`."""
    defaults: dict[str, Any] = {
        "id": uuid.uuid7(),
        "type_code": PLAIN.code,
        "event_id": uuid.uuid7(),
        "params": {"reference": REFERENCE},
        "priority": Priority.NORMAL,
    }
    row = Notification(
        organization_id=organization_id, recipient_user_id=user_id, **(defaults | values)
    )
    session.add(row)
    await session.flush()
    for channel in channels:
        session.add(NotificationDelivery(notification_id=row.id, channel=channel))
    await session.flush()
    await session.refresh(row)
    made = Made(row.id, row.created_at)
    await session.commit()
    return made


async def recorded(session: AsyncSession, event_id: uuid.UUID) -> dict[uuid.UUID, Notification]:
    """The notifications the event raised, by recipient."""
    statement = (
        select(Notification)
        .where(Notification.event_id == event_id)
        .execution_options(populate_existing=True)
    )
    return {row.recipient_user_id: row for row in (await session.execute(statement)).scalars()}


async def told_about(session: AsyncSession, entity_id: uuid.UUID) -> list[Notification]:
    """The notifications about a record, oldest first, for the tests of the module that owns it."""
    statement = (
        select(Notification).where(Notification.entity_id == entity_id).order_by(Notification.id)
    )
    return list((await session.execute(statement)).scalars())


async def deliveries(
    session: AsyncSession, notification_id: uuid.UUID
) -> dict[str, NotificationDelivery]:
    """The notification's deliveries, by channel."""
    statement = (
        select(NotificationDelivery)
        .where(NotificationDelivery.notification_id == notification_id)
        .execution_options(populate_existing=True)
    )
    return {row.channel: row for row in (await session.execute(statement)).scalars()}


async def choose(
    session: AsyncSession, user_id: uuid.UUID, kind: Any, channel: Channel, enabled: bool
) -> None:
    session.add(
        NotificationPreference(
            user_id=user_id, type_code=kind.code, channel=channel, enabled=enabled
        )
    )
    await session.flush()


async def configure(
    session: AsyncSession,
    organization_id: uuid.UUID,
    kind: Any,
    *,
    enabled: bool = True,
    email: bool = True,
    push: bool = True,
) -> None:
    session.add(
        NotificationTypeSetting(
            organization_id=organization_id,
            type_code=kind.code,
            enabled=enabled,
            email_enabled=email,
            push_enabled=push,
        )
    )
    await session.flush()
