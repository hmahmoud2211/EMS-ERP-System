"""Domain events through the transactional outbox (ARCHITECTURE §6.4, D-087).

A module declares its event types and their payload models in `register(registry)`:

    SUSPENDED = EventType("employees.employee.suspended", EmployeeSuspended)
    registry.events.add_types("employees", SUSPENDED)

Its services record an event in the same transaction as the change, and commit both together:

    await emit(session, SUSPENDED, EmployeeSuspended(...), aggregate_id=employee.id, ...)

Another module reacts by registering a handler, which the dispatcher worker calls after the commit,
at least once. A handler must therefore be idempotent, and must not commit: the dispatcher commits
its changes together with marking the event dispatched.
"""

import re
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import request_id_var
from app.shared.models.outbox import OutboxEvent
from app.shared.repositories import outbox as repository

EVENT_NAME: Final = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){2}")


@dataclass(frozen=True, slots=True)
class EventType[PayloadT: BaseModel]:
    # `<module>.<aggregate>.<past-tense verb>`, e.g. `employees.employee.suspended`.
    name: str
    payload: type[PayloadT]

    def __post_init__(self) -> None:
        if not EVENT_NAME.fullmatch(self.name):
            msg = f"Event type {self.name!r} must be `<module>.<aggregate>.<verb>`"
            raise ValueError(msg)

    @property
    def module_id(self) -> str:
        return self.name.partition(".")[0]

    @property
    def aggregate_type(self) -> str:
        return self.name.rpartition(".")[0]


@dataclass(frozen=True, slots=True)
class Event[PayloadT: BaseModel]:
    """An event as a handler receives it."""

    id: uuid.UUID
    type: str
    occurred_at: datetime
    organization_id: uuid.UUID | None
    aggregate_id: uuid.UUID
    payload: PayloadT
    # 1 on the first delivery.
    attempt: int


type EventHandler = Callable[[AsyncSession, Event[Any]], Awaitable[None]]


class EventRegistryError(Exception):
    """An event type or handler was registered twice, or outside its module."""


@dataclass
class EventRegistry:
    types: dict[str, EventType[Any]] = field(default_factory=dict)
    handlers: dict[str, list[EventHandler]] = field(default_factory=dict)

    def add_types(self, module_id: str, *event_types: EventType[Any]) -> None:
        """Declares a module's event types. Each name must start with the module id."""
        for event_type in event_types:
            if event_type.module_id != module_id:
                msg = f"Event type {event_type.name!r} is outside module {module_id!r}"
                raise EventRegistryError(msg)
            if event_type.name in self.types:
                msg = f"Event type {event_type.name!r} is already registered"
                raise EventRegistryError(msg)
            self.types[event_type.name] = event_type

    def add_handler[PayloadT: BaseModel](
        self,
        event_type: EventType[PayloadT],
        handler: Callable[[AsyncSession, Event[PayloadT]], Awaitable[None]],
    ) -> None:
        """Calls `handler` for every event of a type that an installed module declared."""
        if self.types.get(event_type.name) is not event_type:
            msg = f"Event type {event_type.name!r} is not registered"
            raise EventRegistryError(msg)
        handlers = self.handlers.setdefault(event_type.name, [])
        if handler in handlers:
            msg = f"Handler {handler.__qualname__!r} is already registered for {event_type.name!r}"
            raise EventRegistryError(msg)
        handlers.append(handler)


async def emit[PayloadT: BaseModel](
    session: AsyncSession,
    event_type: EventType[PayloadT],
    payload: PayloadT,
    *,
    aggregate_id: uuid.UUID,
    organization_id: uuid.UUID | None,
) -> uuid.UUID:
    """Adds the event to the session's transaction. It is stored when the caller commits."""
    if type(payload) is not event_type.payload:
        msg = f"{event_type.name} needs a {event_type.payload.__name__} payload"
        raise TypeError(msg)
    event = OutboxEvent(
        id=uuid.uuid7(),
        event_type=event_type.name,
        aggregate_type=event_type.aggregate_type,
        aggregate_id=aggregate_id,
        organization_id=organization_id,
        payload=payload.model_dump(mode="json"),
        request_id=request_id_var.get(),
    )
    repository.add(session, event)
    return event.id
