"""Which channels a notification goes out on (D-091).

The app always keeps the notification. Email and push each need the organization's flag for the
channel (`notifications.email`, `notifications.push`), the organization's setting for the type, and
the user's choice, which a mandatory type ignores. With no settings saved, a type's own defaults
apply, and every user's choice is on.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final, Self

from app.modules.notifications.enums import Channel
from app.modules.notifications.models import NotificationTypeSetting
from app.shared.services.configuration import Configuration, FeatureFlagDefinition
from app.shared.services.notification_types import NotificationType

MODULE_FLAG: Final = FeatureFlagDefinition("module.notifications", default=False)
EMAIL_FLAG: Final = FeatureFlagDefinition("notifications.email", default=True)
# Off until the owner chooses a push gateway (Q-018); no gateway is built in yet either.
PUSH_FLAG: Final = FeatureFlagDefinition("notifications.push", default=False)
FLAGS: Final = (MODULE_FLAG, EMAIL_FLAG, PUSH_FLAG)
CHANNEL_FLAGS: Final = {Channel.EMAIL: EMAIL_FLAG.key, Channel.PUSH: PUSH_FLAG.key}


@dataclass(frozen=True, slots=True)
class TypeSettings:
    """An organization's choices for a type."""

    enabled: bool
    email: bool
    push: bool

    @classmethod
    def of(cls, kind: NotificationType[Any], row: NotificationTypeSetting | None) -> Self:
        if row is None:
            return cls(enabled=True, email=kind.email, push=kind.push)
        return cls(enabled=row.enabled, email=row.email_enabled, push=row.push_enabled)

    def allows(self, channel: Channel) -> bool:
        return self.enabled and (self.email if channel is Channel.EMAIL else self.push)


def open_channels(settings: TypeSettings, configuration: Configuration) -> list[Channel]:
    """The channels the organization sends the type on, whatever each user chose."""
    return [
        channel
        for channel in Channel
        if configuration.flag(CHANNEL_FLAGS[channel]) and settings.allows(channel)
    ]


def user_channels(
    kind: NotificationType[Any], open_to_all: list[Channel], chosen: Mapping[Channel, bool]
) -> list[Channel]:
    """The channels one user gets, among those the organization sends on."""
    return [channel for channel in open_to_all if kind.mandatory or chosen.get(channel, True)]
