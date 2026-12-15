"""The live socket end to end: real sign-in, Redis, and the worker's dispatcher (D-091)."""

import uuid
from collections.abc import AsyncIterator
from dataclasses import replace

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.notifications.services.live_socket import CloseCode
from app.modules.notifications.tests.signed_in import SignedIn, member_account, signed_in
from app.modules.notifications.tests.support import (
    PLAIN,
    REFERENCE,
    Members,
    Switches,
    extend_with,
    note,
    recorded,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.live import RedisLivePublisher, user_channel
from tests.support.access import GrantTable
from tests.support.http import app_of, signed_in_client
from tests.support.jobs import dispatch, job_sessions
from tests.support.websocket import SocketClient, connected

WS = "/api/v1/ws"


@pytest.fixture
async def live_client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, switches: Switches
) -> AsyncIterator[httpx.AsyncClient]:
    """With real sign-in; the socket's own sessions share the test's connection."""
    async with signed_in_client(
        settings, db_session, grants, extend=extend_with(switches)
    ) as test_client:
        app = app_of(test_client)
        app.state.resources = replace(app.state.resources, session_factory=job_sessions(db_session))
        yield test_client


@pytest.fixture
def app(live_client: httpx.AsyncClient) -> FastAPI:
    return app_of(live_client)


@pytest.fixture
async def member(
    live_client: httpx.AsyncClient, db_session: AsyncSession, settings: Settings, members: Members
) -> SignedIn:
    account = await member_account(db_session, settings, members)
    return await signed_in(live_client, account, members)


async def _authenticate(socket: SocketClient, member: SignedIn) -> None:
    await socket.send(type="auth", data={"access_token": member.tokens.access_token})
    assert (await socket.receive())["type"] == "auth.ok"


async def _subscribed(app: FastAPI, user_id: uuid.UUID) -> None:
    """Waits for the socket's subscription, which starts after it says `auth.ok`."""
    resources = app.state.resources
    channel = user_channel(resources.settings.rate_limit_namespace, user_id)
    for _ in range(500):
        ((_, count),) = await resources.redis.pubsub_numsub(channel)
        if count:
            return
    pytest.fail("The socket never subscribed")


async def test_a_new_notification_reaches_the_open_app(
    live_client: httpx.AsyncClient,
    app: FastAPI,
    db_session: AsyncSession,
    settings: Settings,
    registry: ModuleRegistry,
    members: Members,
    member: SignedIn,
) -> None:
    """The socket says that something changed; the app then reads it over REST."""
    publisher = RedisLivePublisher(app.state.resources.redis, settings.rate_limit_namespace)
    colleague = await members.user()
    async with connected(app, WS) as socket:
        await _authenticate(socket, member)
        await _subscribed(app, member.account.id)
        await note(db_session, members.organization_id, colleague.id)
        event_id = await note(db_session, members.organization_id, member.account.id)
        await dispatch(db_session, registry, publisher)
        message = await socket.receive()
    ((_, row),) = (await recorded(db_session, event_id)).items()
    notification_id = str(row.id)
    assert message["type"] == "notification.created"
    assert message["data"] == {
        "organization_id": str(members.organization_id),
        "notification_id": notification_id,
        "type_code": PLAIN.code,
    }
    assert REFERENCE not in str(message)
    listed = await live_client.get("/api/v1/notifications", headers=member.headers)
    assert [item["id"] for item in listed.json()["items"]] == [notification_id]


async def test_a_forged_token_is_refused(app: FastAPI) -> None:
    async with connected(app, WS) as socket:
        await socket.send(type="auth", data={"access_token": "not.a.token"})
        assert await socket.closed() == CloseCode.UNAUTHENTICATED


async def test_signing_out_ends_the_socket_at_the_next_check(
    live_client: httpx.AsyncClient,
    app: FastAPI,
    member: SignedIn,
) -> None:
    """Here the app's next message is the check; otherwise it comes within a minute."""
    async with connected(app, WS) as socket:
        await _authenticate(socket, member)
        signed_out = await live_client.post("/api/v1/auth/logout", headers=member.tokens.headers)
        assert signed_out.status_code in {200, 204}, signed_out.text
        await socket.send(type="auth", data={"access_token": member.tokens.access_token})
        assert await socket.closed() == CloseCode.FORBIDDEN
