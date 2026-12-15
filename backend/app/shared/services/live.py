"""Live updates for the app's WebSocket (API_CONVENTIONS §14, D-033, D-091).

A live message only signals that something changed; the app refetches over REST. It goes out after
the transaction that made the change commits, so the app never refetches before the data is there:

    publish_after_commit(session, LiveMessage(user_id, organization_id, "notification.created", {}))

The outbox dispatcher sends what a handler left this way once it commits, and drops it when the
handler fails (`take`). Messages are published on Redis, on one channel per user, and each API
process forwards a user's channel to that user's open sockets. Delivery is at most once.
"""

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final, Protocol

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("ems.live")

_PENDING: Final = "live_messages"


@dataclass(frozen=True, slots=True)
class LiveMessage:
    user_id: uuid.UUID
    # The organization the change belongs to, so the app can tell whether it concerns the active
    # one; None for the account's own changes.
    organization_id: uuid.UUID | None
    type: str
    # Ids and codes only, never record content.
    data: dict[str, Any] = field(default_factory=dict)

    def envelope(self) -> dict[str, Any]:
        """The message as the socket sends it."""
        data = {"organization_id": str(self.organization_id) if self.organization_id else None}
        return {
            "id": str(uuid.uuid7()),
            "type": self.type,
            "data": data | self.data,
            "sent_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        }


def publish_after_commit(session: AsyncSession, message: LiveMessage) -> None:
    session.info.setdefault(_PENDING, []).append(message)


def take(session: AsyncSession) -> list[LiveMessage]:
    """The messages waiting on the session, which no longer holds them."""
    messages: list[LiveMessage] = session.info.pop(_PENDING, [])
    return messages


def user_channel(namespace: str, user_id: uuid.UUID) -> str:
    return f"{namespace}:live:user:{user_id}" if namespace else f"live:user:{user_id}"


class LivePublisher(Protocol):
    async def publish(self, messages: list[LiveMessage]) -> None: ...


@dataclass(frozen=True)
class RedisLivePublisher:
    redis: Redis
    namespace: str

    async def publish(self, messages: list[LiveMessage]) -> None:
        """Never raises: a lost message only means the app refetches later."""
        for message in messages:
            try:
                channel = user_channel(self.namespace, message.user_id)
                await self.redis.publish(channel, json.dumps(message.envelope()))
            except Exception as error:  # Redis being down must not fail the committed work.
                logger.warning("live message not published", extra={"error": type(error).__name__})
