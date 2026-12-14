"""Sign-in helpers for the auth tests. Every account and password is synthetic."""

import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx

from app.modules.users.tests.factories import PASSWORD, Account

LOGIN: Final = "/api/v1/auth/login"
REFRESH: Final = "/api/v1/auth/refresh"
LOGOUT: Final = "/api/v1/auth/logout"
ME: Final = "/api/v1/me"
SESSIONS: Final = "/api/v1/me/sessions"


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str
    session_id: uuid.UUID

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}

    def acting_in(self, organization_id: uuid.UUID) -> dict[str, str]:
        return self.headers | {"X-Organization-ID": str(organization_id)}


def tokens_of(response: httpx.Response) -> Tokens:
    assert response.status_code == 200, response.text
    body = response.json()
    return Tokens(body["access_token"], body["refresh_token"], uuid.UUID(body["session_id"]))


async def login(
    client: httpx.AsyncClient, identifier: str, password: str = PASSWORD, **extra: Any
) -> httpx.Response:
    headers = extra.pop("headers", None)
    body = {"identifier": identifier, "password": password} | extra
    return await client.post(LOGIN, json=body, headers=headers)


async def sign_in(client: httpx.AsyncClient, account: Account, **extra: Any) -> Tokens:
    return tokens_of(await login(client, account.email, **extra))


async def refresh(client: httpx.AsyncClient, refresh_token: str) -> httpx.Response:
    return await client.post(REFRESH, json={"refresh_token": refresh_token})


def failure_of(response: httpx.Response) -> dict[str, Any]:
    """The error envelope without its request id, to compare two failures."""
    error: dict[str, Any] = dict(response.json()["error"])
    error.pop("request_id")
    return {"status": response.status_code, "error": error}
