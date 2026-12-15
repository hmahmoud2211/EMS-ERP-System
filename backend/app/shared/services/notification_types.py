"""Notification types (ARCHITECTURE §15, D-091): which events tell whom, and what.

A module declares the types its events raise, in `register(registry)`:

    ASSIGNED = NotificationType(
        "approvals.task_assigned", TASK_ASSIGNED, describe_assignment, link="/requests/tasks/{id}"
    )
    registry.add_notification_types("approvals", ASSIGNED)

When the outbox dispatches such an event, `describe` names the recipients, the record, and the
values the in-app text shows. The installed `notifications` module then records one notification
per recipient, at most once per event, with its email and push deliveries. Without it, nothing is
recorded.

Texts live in the declaring module's catalogs, under `notifications.<module>.<name>`: `title` and
`body`, which may use the params and are shown only in the app, after sign-in; and `preview`,
which email and push carry, and which never uses them, so no record content leaves the app
(requirements §22, SECURITY §7). The link is a route of the app, fixed in code (`app_links.py`).
"""

import re
import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final, Protocol

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.app_links import check_link, link_to
from app.shared.services.outbox import Event, EventType

TYPE_CODE: Final = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")


class Priority(StrEnum):
    NORMAL = "normal"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class NotificationMessage:
    recipient_user_ids: frozenset[uuid.UUID]
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    # The record's own route, when the type's `link` doesn't fit every record it is about.
    link: str | None = None
    # Shown in the app's title and body only. Short display values, never confidential fields.
    params: Mapping[str, str] = field(default_factory=dict)


type Describe[PayloadT: BaseModel] = Callable[
    [AsyncSession, Event[PayloadT]], Awaitable[NotificationMessage | None]
]


@dataclass(frozen=True, slots=True)
class NotificationType[PayloadT: BaseModel]:
    # `<module>.<name>`, e.g. `approvals.task_assigned`.
    code: str
    event_type: EventType[PayloadT]
    describe: Describe[PayloadT]
    # The app route it opens, unless the message names one; `{id}` becomes its `entity_id`.
    link: str | None = None
    priority: Priority = Priority.NORMAL
    # The channels on until the organization or the user turns them off; the app always keeps the
    # notification itself. A mandatory type and its email can't be turned off.
    email: bool = True
    push: bool = True
    mandatory: bool = False

    def __post_init__(self) -> None:
        if not TYPE_CODE.fullmatch(self.code):
            msg = f"Notification type {self.code!r} must be `<module>.<name>`"
            raise ValueError(msg)
        check_link(self.link, f"Notification type {self.code!r}")

    @property
    def module_id(self) -> str:
        return self.code.partition(".")[0]

    def link_for(self, message: NotificationMessage) -> str | None:
        return link_to(message.link or self.link, message.entity_id)

    def text_key(self, part: str) -> str:
        module_id, _, name = self.code.partition(".")
        return f"notifications.{module_id}.{name}.{part}"


class NotificationSink(Protocol):
    """Set by `notifications`: records what the event's types describe."""

    async def __call__(
        self,
        session: AsyncSession,
        event: Event[Any],
        types: Sequence[NotificationType[Any]],
        /,
    ) -> None: ...


class NotificationRegistryError(Exception):
    """A type was registered twice, or outside its module."""


@dataclass
class NotificationRegistry:
    types: dict[str, NotificationType[Any]] = field(default_factory=dict)
    sink: NotificationSink | None = None

    def add_types(self, module_id: str, *types: NotificationType[Any]) -> list[EventType[Any]]:
        """Adds the types; returns the event types that had none before, to subscribe to."""
        new_events: list[EventType[Any]] = []
        for kind in types:
            if kind.module_id != module_id:
                msg = f"Notification type {kind.code!r} is outside module {module_id!r}"
                raise NotificationRegistryError(msg)
            if kind.code in self.types:
                msg = f"Notification type {kind.code!r} is already registered"
                raise NotificationRegistryError(msg)
            if not self.for_event(kind.event_type.name) and kind.event_type not in new_events:
                new_events.append(kind.event_type)
            self.types[kind.code] = kind
        return new_events

    def for_event(self, event_type: str) -> list[NotificationType[Any]]:
        return [kind for kind in self.types.values() if kind.event_type.name == event_type]

    async def handle(self, session: AsyncSession, event: Event[Any]) -> None:
        """The outbox handler of every event that raises notifications."""
        if self.sink is not None:
            await self.sink(session, event, self.for_event(event.type))
