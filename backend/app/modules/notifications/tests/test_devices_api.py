"""Push devices: `/push-devices` (D-091). The session decides whose the device is."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.notifications.models import PushDevice
from app.modules.notifications.services.devices import DEVICE_LOCK, token_id
from app.modules.notifications.tests.signed_in import SignedIn, member_account, signed_in
from app.modules.notifications.tests.support import Members, Switches, extend_with
from app.modules.users.tests.factories import Account
from app.shared.services.locks import lock_key
from tests.support.access import GrantTable
from tests.support.api import error_code
from tests.support.http import signed_in_client
from tests.support.locks import held_advisory_locks

DEVICES = "/api/v1/push-devices"


@pytest.fixture
async def real_client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, switches: Switches
) -> AsyncIterator[httpx.AsyncClient]:
    """With real sign-in: the header authenticator's callers have no session."""
    async with signed_in_client(
        settings, db_session, grants, extend=extend_with(switches)
    ) as test_client:
        yield test_client


@pytest.fixture
async def account(db_session: AsyncSession, settings: Settings, members: Members) -> Account:
    return await member_account(db_session, settings, members)


@pytest.fixture
async def member(real_client: httpx.AsyncClient, account: Account, members: Members) -> SignedIn:
    return await signed_in(real_client, account, members)


def _token() -> str:
    return f"SyntheticPushToken[{uuid.uuid7().hex}]"


async def _register(
    client: httpx.AsyncClient, member: SignedIn, token: str, platform: str = "ios"
) -> dict[str, Any]:
    response = await client.post(
        DEVICES, headers=member.headers, json={"platform": platform, "token": token}
    )
    assert response.status_code == 201, response.text
    assert token not in response.text
    body: dict[str, Any] = response.json()
    return body


async def _devices(session: AsyncSession) -> list[PushDevice]:
    statement = select(PushDevice).execution_options(populate_existing=True)
    return list((await session.execute(statement)).scalars())


async def test_registers_the_installation_for_the_current_session(
    real_client: httpx.AsyncClient, db_session: AsyncSession, member: SignedIn
) -> None:
    token = _token()
    body = await _register(real_client, member, token)
    assert set(body) == {"id", "platform", "created_at", "last_seen_at"}
    (device,) = await _devices(db_session)
    assert (device.user_id, device.session_id) == (member.account.id, member.tokens.session_id)
    assert (device.token, device.platform) == (token, "ios")


async def test_registering_again_refreshes_the_same_device(
    real_client: httpx.AsyncClient, db_session: AsyncSession, member: SignedIn
) -> None:
    token = _token()
    first = await _register(real_client, member, token)
    again = await _register(real_client, member, token, platform="android")
    assert (again["id"], again["platform"]) == (first["id"], "android")
    assert again["last_seen_at"] > first["last_seen_at"]
    assert len(await _devices(db_session)) == 1


async def test_two_first_registrations_run_one_at_a_time(
    real_client: httpx.AsyncClient, db_session: AsyncSession, member: SignedIn
) -> None:
    token = _token()
    await _register(real_client, member, token)
    assert lock_key(DEVICE_LOCK, token_id(token)) in await held_advisory_locks(db_session)


async def test_a_token_moves_to_whoever_signed_in_last(
    real_client: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    members: Members,
    member: SignedIn,
) -> None:
    """A handed-over phone, and the same user's new session on it."""
    token = _token()
    await _register(real_client, member, token)
    colleague = await signed_in(
        real_client, await member_account(db_session, settings, members), members
    )
    await _register(real_client, colleague, token)
    (device,) = await _devices(db_session)
    assert device.user_id == colleague.account.id
    anew = await signed_in(real_client, colleague.account, members)
    await _register(real_client, anew, token)
    (device,) = await _devices(db_session)
    assert (device.user_id, device.session_id) == (colleague.account.id, anew.tokens.session_id)


async def test_only_the_owner_removes_a_device(
    real_client: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    members: Members,
    member: SignedIn,
) -> None:
    device_id = (await _register(real_client, member, _token()))["id"]
    colleague = await signed_in(
        real_client, await member_account(db_session, settings, members), members
    )
    url = f"{DEVICES}/{device_id}"
    refused = await real_client.delete(url, headers=colleague.headers)
    assert error_code(refused) == (404, "not_found")
    assert len(await _devices(db_session)) == 1
    assert (await real_client.delete(url, headers=member.headers)).status_code == 204
    assert await _devices(db_session) == []
    assert (await real_client.delete(url, headers=member.headers)).status_code == 404


async def test_a_caller_without_a_session_has_no_device(
    client: httpx.AsyncClient, members: Members
) -> None:
    caller = await members.caller()
    response = await client.post(
        DEVICES, headers=caller.headers, json={"platform": "ios", "token": _token()}
    )
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize(
    "body",
    [
        {"platform": "web", "token": "x"},
        {"platform": "ios", "token": ""},
        {"platform": "ios", "token": "x" * 501},
        {"platform": "ios"},
    ],
)
async def test_refuses_what_is_not_a_device(
    real_client: httpx.AsyncClient, member: SignedIn, body: dict[str, str]
) -> None:
    response = await real_client.post(DEVICES, headers=member.headers, json=body)
    assert response.status_code == 422
