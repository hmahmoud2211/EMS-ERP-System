"""The login history (SECURITY §3.2): every attempt, logout, and token event, with its client.

Identifiers are masked before they are stored. The audit module adds append-only protection and
the history viewer (P1-13).
"""

import ipaddress
import uuid
from dataclasses import dataclass
from typing import Final

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.enums import ClientPlatform, LoginEventType
from app.modules.auth.models import LoginEvent

USER_AGENT_MAX: Final = 300
APP_VERSION_MAX: Final = 30


@dataclass(frozen=True)
class ClientInfo:
    """Where a request comes from, as far as the server can tell."""

    ip_address: str | None
    user_agent: str | None
    platform: ClientPlatform | None
    app_version: str | None

    @classmethod
    def of(cls, request: Request) -> ClientInfo:
        platform = request.headers.get("x-client-platform", "").lower()
        version = request.headers.get("x-client-version")
        user_agent = request.headers.get("user-agent")
        return cls(
            ip_address=_ip_address(request),
            user_agent=user_agent[:USER_AGENT_MAX] if user_agent else None,
            platform=ClientPlatform(platform) if platform in set(ClientPlatform) else None,
            app_version=version[:APP_VERSION_MAX] if version else None,
        )


def _ip_address(request: Request) -> str | None:
    """The peer address. Behind a proxy, the server must be run with trusted proxy headers."""
    if request.client is None:
        return None
    try:
        return str(ipaddress.ip_address(request.client.host))
    except ValueError:
        return None


def mask_identifier(identifier: str) -> str:
    """`a***@example.com` for an email, `E***7` for an employee code."""
    local, at, domain = identifier.partition("@")
    if at:
        return f"{local[:1]}***@{domain}"[:120]
    if len(identifier) <= 2:
        return "***"
    return f"{identifier[:1]}***{identifier[-1:]}"


def record_event(
    session: AsyncSession,
    event_type: LoginEventType,
    client: ClientInfo,
    *,
    user_id: uuid.UUID | None = None,
    session_id: uuid.UUID | None = None,
    identifier: str | None = None,
    failure_reason: str | None = None,
    device_id: uuid.UUID | None = None,
) -> None:
    """Adds the event to the unit of work; it is written with the caller's commit."""
    session.add(
        LoginEvent(
            user_id=user_id,
            session_id=session_id,
            identifier_masked=mask_identifier(identifier) if identifier else None,
            event_type=event_type,
            failure_reason=failure_reason,
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            device_id=device_id,
        )
    )
