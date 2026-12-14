"""The request body size limit (SECURITY §10): `413 payload_too_large` past the configured size.

A declared `Content-Length` over the limit is refused before the body is read. A body sent without
one (chunked) is counted as it arrives, and reading stops at the limit, so the API never buffers
more than the limit allows.
"""

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.error_handlers import error_response
from app.core.exceptions import ErrorCode


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length")
        if declared is not None and declared.isdigit() and int(declared) > self.max_bytes:
            response = error_response(ErrorCode.PAYLOAD_TOO_LARGE, 413)
            await response(scope, receive, send)
            return

        received = 0

        async def counted() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # FastAPI passes HTTPExceptions raised while reading the body through, and the
                    # handlers turn it into the `payload_too_large` envelope.
                    raise HTTPException(status_code=413)
            return message

        await self.app(scope, counted, send)
