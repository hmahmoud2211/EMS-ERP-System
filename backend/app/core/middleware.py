"""Request context middleware (pure ASGI).

Sets the request id and locale, adds the standard response headers, writes the access log, and turns
unexpected exceptions into a logged internal_error envelope. API requests from an app that is too
old are refused before they reach a route (`client_version`).
"""

import ipaddress
import logging
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.client_version import client_refusal
from app.core.error_handlers import error_response
from app.core.exceptions import ERROR_STATUS, ErrorCode
from app.core.i18n import negotiate_locale
from app.core.request_context import (
    client_ip_var,
    locale_var,
    organization_id_var,
    request_id_var,
    user_agent_var,
    user_id_var,
)

access_logger = logging.getLogger("ems.access")
error_logger = logging.getLogger("ems.errors")

_QUIET_PATH_PREFIX = "/health/"
USER_AGENT_MAX = 300


def client_ip(scope: Scope) -> str | None:
    """The peer address, normalized, or None when the server doesn't know it."""
    client = scope.get("client")
    if not client:
        return None
    try:
        return str(ipaddress.ip_address(client[0]))
    except ValueError:
        return None


def resolve_request_id(raw: str | None) -> str:
    """Accepts a client-supplied UUID, otherwise generates a UUIDv7 (API_CONVENTIONS §8)."""
    if raw:
        try:
            return str(uuid.UUID(raw))
        except ValueError:
            pass
    return str(uuid.uuid7())


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        request_id = resolve_request_id(headers.get("x-request-id"))
        locale = negotiate_locale(headers.get("accept-language"))
        request_id_token = request_id_var.set(request_id)
        locale_token = locale_var.set(locale)
        # Authentication and the organization context fill these in; they never outlive a request.
        user_token = user_id_var.set(None)
        organization_token = organization_id_var.set(None)
        user_agent = headers.get("user-agent")
        client_tokens = (
            client_ip_var.set(client_ip(scope)),
            user_agent_var.set(user_agent[:USER_AGENT_MAX] if user_agent else None),
        )
        is_api = scope["path"].startswith("/api/")
        status_code = 500
        response_started = False
        started_at = time.perf_counter()

        async def send_with_headers(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                response_headers = MutableHeaders(scope=message)
                response_headers["X-Request-ID"] = request_id
                response_headers["Content-Language"] = locale
                if is_api:
                    response_headers["Cache-Control"] = "no-store"
            await send(message)

        try:
            settings = scope["app"].state.settings
            refusal = client_refusal(settings, scope["path"], headers) if is_api else None
            if refusal is not None:
                response = error_response(refusal, ERROR_STATUS[refusal])
                await response(scope, receive, send_with_headers)
            else:
                await self.app(scope, receive, send_with_headers)
        except Exception:
            error_logger.exception("Unhandled exception", extra={"path": scope["path"]})
            if response_started:
                raise
            response = error_response(ErrorCode.INTERNAL_ERROR, 500)
            await response(scope, receive, send_with_headers)
        finally:
            self._log_access(scope, headers, status_code, started_at)
            request_id_var.reset(request_id_token)
            locale_var.reset(locale_token)
            user_id_var.reset(user_token)
            organization_id_var.reset(organization_token)
            client_ip_var.reset(client_tokens[0])
            user_agent_var.reset(client_tokens[1])

    @staticmethod
    def _log_access(scope: Scope, headers: Headers, status_code: int, started_at: float) -> None:
        route_name = getattr(scope.get("route"), "name", None)
        # Plain Starlette routes (the Swagger UI pages) set only the endpoint.
        endpoint_name = getattr(scope.get("endpoint"), "__name__", None)
        level = logging.DEBUG if scope["path"].startswith(_QUIET_PATH_PREFIX) else logging.INFO
        access_logger.log(
            level,
            "request",
            extra={
                "method": scope["method"],
                # The operationId names the endpoint without ids or query strings (SECURITY §12).
                "operation": route_name or endpoint_name or "unmatched",
                "status": status_code,
                "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
                "client_version": headers.get("x-client-version"),
                "client_platform": headers.get("x-client-platform"),
            },
        )
