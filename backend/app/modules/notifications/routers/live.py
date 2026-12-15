"""The app's live socket: `/ws` (API_CONVENTIONS §14, D-091).

It authenticates with its first message (`LiveSocket`), so it declares no access rule; the token
is checked by the verifier `auth` registers, against a session of its own each time.
"""

import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from app.core.resources import get_resources
from app.core.security import Principal
from app.modules.notifications.routers.common import TAGS
from app.modules.notifications.services.live_socket import CloseCode, DisconnectedError, LiveSocket
from app.shared.registries import get_registry
from app.shared.services.live import user_channel

router = APIRouter(tags=TAGS)


class _Socket:
    def __init__(self, websocket: WebSocket) -> None:
        self.websocket = websocket

    async def receive_text(self) -> str:
        try:
            return await self.websocket.receive_text()
        except WebSocketDisconnect as error:
            raise DisconnectedError from error

    async def send_text(self, data: str) -> None:
        try:
            await self.websocket.send_text(data)
        except (WebSocketDisconnect, RuntimeError) as error:  # Closed while sending.
            raise DisconnectedError from error

    async def close(self, code: int) -> None:
        if self.websocket.application_state is WebSocketState.CONNECTED:
            await self.websocket.close(code)


@router.websocket("/ws", name="notifications_live")
async def live(websocket: WebSocket) -> None:
    resources = get_resources(websocket.app)
    verifier = get_registry(websocket.app).token_verifier
    await websocket.accept()
    if verifier is None:
        await websocket.close(CloseCode.UNAUTHENTICATED)
        return

    async def verify(token: str) -> Principal:
        async with resources.session_factory() as session:
            return await verifier(websocket, session, token)

    async def subscribe(user_id: uuid.UUID) -> AsyncIterator[str]:
        pubsub = resources.redis.pubsub()
        await pubsub.subscribe(user_channel(resources.settings.rate_limit_namespace, user_id))
        try:
            async for item in pubsub.listen():
                if item["type"] == "message":
                    yield item["data"]
        finally:
            await pubsub.aclose()

    await LiveSocket(_Socket(websocket), verify, subscribe).run()
