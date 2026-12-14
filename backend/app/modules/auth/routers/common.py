"""Dependencies shared by the module's routers."""

from typing import Annotated, Any

from fastapi import Depends, Request

from app.modules.auth.services.events import ClientInfo

TAGS: list[str | Any] = ["auth"]


def _client(request: Request) -> ClientInfo:
    return ClientInfo.of(request)


Client = Annotated[ClientInfo, Depends(_client)]
