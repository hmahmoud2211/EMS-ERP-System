"""Sessions (SECURITY §3.5): the list, ending one, logout, and what ends them all."""

import uuid

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuthSession, LoginEvent
from app.modules.auth.tests.api import (
    LOGOUT,
    ME,
    SESSIONS,
    login,
    refresh,
    sign_in,
)
from app.modules.users.interface import User
from app.modules.users.tests.factories import PASSWORD, Account
from tests.support.api import error_code
from tests.support.audit import security_events_of


async def _act_on_user(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    user_id: uuid.UUID,
    action: str,
    **body: object,
) -> httpx.Response:
    version = (await client.get(f"/api/v1/users/{user_id}", headers=headers)).json()["version"]
    url = f"/api/v1/users/{user_id}/actions/{action}"
    return await client.post(url, headers=headers, json=body | {"version": version})


async def test_lists_live_sessions_and_marks_the_current_one(
    client: httpx.AsyncClient, member: Account
) -> None:
    phone = await sign_in(client, member, device_name="Synthetic Phone")
    tablet = await sign_in(client, member, device_name="Synthetic Tablet")
    ended = await sign_in(client, member, device_name="Synthetic Old Phone")
    assert (await client.post(LOGOUT, headers=ended.headers)).status_code == 204

    response = await client.get(SESSIONS, headers=tablet.headers)

    assert response.status_code == 200
    items = response.json()["items"]
    assert [(item["device_name"], item["current"]) for item in items] == [
        ("Synthetic Tablet", True),
        ("Synthetic Phone", False),
    ]
    assert {item["id"] for item in items} == {str(phone.session_id), str(tablet.session_id)}
    network = items[0]["ip_network"]
    assert network.startswith("198.")
    assert network.endswith(".0/24")


async def test_ends_another_session_of_the_user(
    unlimited_client: httpx.AsyncClient, member: Account
) -> None:
    client = unlimited_client
    current = await sign_in(client, member)
    other = await sign_in(client, member)

    ended = await client.delete(f"{SESSIONS}/{other.session_id}", headers=current.headers)

    assert ended.status_code == 204
    assert error_code(await client.get(ME, headers=other.headers)) == (401, "token_invalid")
    assert error_code(await refresh(client, other.refresh_token)) == (401, "token_invalid")
    assert (await client.get(ME, headers=current.headers)).status_code == 200
    again = await client.delete(f"{SESSIONS}/{other.session_id}", headers=current.headers)
    assert error_code(again) == (404, "not_found")


async def test_cannot_end_someone_elses_session(
    client: httpx.AsyncClient, member: Account, admin: Account
) -> None:
    mine = await sign_in(client, member)
    theirs = await sign_in(client, admin)
    response = await client.delete(f"{SESSIONS}/{theirs.session_id}", headers=mine.headers)
    assert error_code(response) == (404, "not_found")
    assert (await client.get(ME, headers=theirs.headers)).status_code == 200


async def test_logout_ends_the_current_session(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)

    assert (await client.post(LOGOUT, headers=tokens.headers)).status_code == 204

    assert error_code(await client.get(ME, headers=tokens.headers)) == (401, "token_invalid")
    assert error_code(await refresh(client, tokens.refresh_token)) == (401, "token_invalid")
    session = await db_session.get(AuthSession, tokens.session_id, populate_existing=True)
    assert session is not None
    assert session.revoked_reason == "logout"
    events = select(LoginEvent.event_type).where(LoginEvent.session_id == tokens.session_id)
    assert list((await db_session.execute(events)).scalars()) == ["login_success", "logout"]
    assert error_code(await client.post(LOGOUT)) == (401, "authentication_required")


async def test_a_password_change_ends_every_other_session(
    unlimited_client: httpx.AsyncClient, member: Account
) -> None:
    client = unlimited_client
    current = await sign_in(client, member)
    other = await sign_in(client, member)
    body = {"current_password": PASSWORD, "new_password": "maple-river-stone-2"}

    assert (
        await client.post(f"{ME}/password", headers=current.headers, json=body)
    ).status_code == 204

    assert (await client.get(ME, headers=current.headers)).status_code == 200
    assert error_code(await client.get(ME, headers=other.headers)) == (401, "token_invalid")
    assert error_code(await login(client, member.email)) == (401, "invalid_credentials")
    assert (await login(client, member.email, "maple-river-stone-2")).status_code == 200


async def test_a_forced_password_change_blocks_everything_but_me(
    unlimited_client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Account,
    organization_id: uuid.UUID,
) -> None:
    """Until the password changes, permission routes answer `password_change_required`."""
    client = unlimited_client
    user = await db_session.get(User, admin.id)
    assert user is not None
    user.must_change_password = True
    await db_session.commit()
    response = await login(client, admin.email)
    assert response.json()["password_change_required"] is True
    tokens = await sign_in(client, admin)
    headers = tokens.acting_in(organization_id)

    assert error_code(await client.get("/api/v1/users", headers=headers)) == (
        403,
        "password_change_required",
    )
    assert (await client.get(ME, headers=tokens.headers)).status_code == 200
    assert (await client.get(SESSIONS, headers=tokens.headers)).status_code == 200
    body = {"current_password": PASSWORD, "new_password": "maple-river-stone-2"}
    assert (
        await client.post(f"{ME}/password", headers=tokens.headers, json=body)
    ).status_code == 204
    assert (await client.get("/api/v1/users", headers=headers)).status_code == 200


async def test_suspension_ends_every_session_and_blocks_sign_in(
    unlimited_client: httpx.AsyncClient,
    db_session: AsyncSession,
    member: Account,
    admin: Account,
    organization_id: uuid.UUID,
) -> None:
    client = unlimited_client
    phone = await sign_in(client, member)
    tablet = await sign_in(client, member)
    headers = (await sign_in(client, admin)).acting_in(organization_id)

    suspended = await _act_on_user(client, headers, member.id, "suspend", reason="Synthetic")
    assert suspended.status_code == 200, suspended.text

    for tokens in (phone, tablet):
        assert error_code(await client.get(ME, headers=tokens.headers)) == (
            403,
            "account_suspended",
        )
        assert error_code(await refresh(client, tokens.refresh_token)) == (403, "account_suspended")
        session = await db_session.get(AuthSession, tokens.session_id, populate_existing=True)
        assert session is not None
        assert session.revoked_reason == "suspension"
    assert error_code(await login(client, member.email)) == (403, "account_suspended")

    assert (await _act_on_user(client, headers, member.id, "reactivate")).status_code == 200
    assert error_code(await client.get(ME, headers=phone.headers)) == (401, "token_invalid")
    assert (await login(client, member.email)).status_code == 200


async def test_an_admin_can_end_every_session_of_a_user(
    unlimited_client: httpx.AsyncClient,
    db_session: AsyncSession,
    member: Account,
    admin: Account,
    organization_id: uuid.UUID,
) -> None:
    client = unlimited_client
    tokens = await sign_in(client, member)
    headers = (await sign_in(client, admin)).acting_in(organization_id)

    url = f"/api/v1/users/{member.id}/actions/revoke-sessions"
    assert (await client.post(url, headers=headers)).status_code == 204
    assert error_code(await client.get(ME, headers=tokens.headers)) == (401, "token_invalid")
    assert (await login(client, member.email)).status_code == 200
    assert await security_events_of(db_session, member.id) == ["sessions_revoked"]
