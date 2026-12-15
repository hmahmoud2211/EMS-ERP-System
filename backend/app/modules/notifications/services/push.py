"""Push delivery (D-091, Q-018).

Which gateway carries push, Expo's relay or APNs and FCM directly, is the owner's decision (Q-018),
so none is built in: `notifications.push` is off by default, and a push delivery without a gateway
is suppressed. A gateway receives the type's preview and the app link only, never record content.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class PushMessage:
    # The type's preview in the recipient's language, with no values.
    title: str
    # The app route to open, after sign-in.
    link: str | None


class PushUnavailableError(Exception):
    """The gateway couldn't take the message; the delivery is retried."""


class PushGateway(Protocol):
    async def send(self, tokens: Sequence[str], message: PushMessage) -> None:
        """Raises `PushUnavailableError` when the gateway can't take the message."""
        ...
