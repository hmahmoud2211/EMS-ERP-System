"""A notification's texts, in the reader's language (D-091).

The app's title and body come from the type's catalog entries with the values it stored. Email and
push carry the type's `preview` only, which shows no values. A type no longer installed reads as a
plain notification.
"""

from collections.abc import Mapping
from typing import Any, Final

from app.core.i18n import has_message, translate
from app.shared.services.notification_types import NotificationRegistry, NotificationType

FALLBACK: Final = "notifications.notifications.fallback"


def _key(kind: NotificationType[Any] | None, part: str) -> str:
    if kind is not None and has_message(kind.text_key(part)):
        return kind.text_key(part)
    return f"{FALLBACK}.{part}"


def title(
    registry: NotificationRegistry, type_code: str, locale: str, params: Mapping[str, Any]
) -> str:
    return translate(_key(registry.types.get(type_code), "title"), locale, params)


def body(
    registry: NotificationRegistry, type_code: str, locale: str, params: Mapping[str, Any]
) -> str:
    return translate(_key(registry.types.get(type_code), "body"), locale, params)


def preview(registry: NotificationRegistry, type_code: str, locale: str) -> str:
    """For email and push: never the stored values (requirements §22, SECURITY §7)."""
    return preview_of(registry.types.get(type_code), locale)


def preview_of(kind: NotificationType[Any] | None, locale: str) -> str:
    return translate(_key(kind, "preview"), locale)
