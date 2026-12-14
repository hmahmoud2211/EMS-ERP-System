"""Step-up re-authentication with real sessions (SECURITY §3.7, PERMISSIONS §9)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.auth.models import AuthSession
from app.modules.auth.tests.api import SESSIONS, Tokens, refresh, sign_in
from app.modules.users.interface import User
from app.modules.users.tests.factories import PASSWORD, Account
from app.modules.users.tests.mfa import code, enable_totp
from tests.support.api import error_code, field_errors

REAUTHENTICATE = "/api/v1/auth/reauthenticate"
END_OTHERS = f"{SESSIONS}/actions/end-others"
STEP_UP_REQUIRED = (403, "reauthentication_required")


async def _age(db_session: AsyncSession, tokens: Tokens, minutes: int) -> None:
    """Moves the session's last authentication into the past, instead of waiting."""
    past = datetime.now(UTC) - timedelta(minutes=minutes)
    statement = update(AuthSession).where(AuthSession.id == tokens.session_id)
    await db_session.execute(statement.values(authenticated_at=past))
    await db_session.commit()


async def _live(db_session: AsyncSession, account: Account) -> set[object]:
    statement = select(AuthSession.id).where(
        AuthSession.user_id == account.id, AuthSession.revoked_at.is_(None)
    )
    return set((await db_session.execute(statement)).scalars())


async def test_signing_in_counts_as_recent_for_five_minutes(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    other = await sign_in(client, member)
    current = await sign_in(client, member)
    assert (await client.post(END_OTHERS, headers=current.headers)).status_code == 204
    assert await _live(db_session, member) == {current.session_id}
    assert other.session_id != current.session_id


async def test_the_password_renews_an_expired_step_up(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    await _age(db_session, tokens, minutes=6)
    assert error_code(await client.post(END_OTHERS, headers=tokens.headers)) == STEP_UP_REQUIRED

    wrong = await client.post(REAUTHENTICATE, headers=tokens.headers, json={"password": "nope"})
    assert field_errors(wrong) == {("password", "incorrect")}
    user = await db_session.get(User, member.id, populate_existing=True)
    assert user is not None
    assert user.failed_login_count == 1
    assert error_code(await client.post(END_OTHERS, headers=tokens.headers)) == STEP_UP_REQUIRED

    right = await client.post(REAUTHENTICATE, headers=tokens.headers, json={"password": PASSWORD})
    assert (right.status_code, right.json()) == (200, {"valid_for": 300})
    assert (await client.post(END_OTHERS, headers=tokens.headers)).status_code == 204


async def test_a_totp_code_renews_it_once_and_a_recovery_code_does_not(
    client: httpx.AsyncClient, settings: Settings, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    setup = await enable_totp(db_session, settings, member.id)
    await _age(db_session, tokens, minutes=6)
    current = code(setup.secret)
    renewed = await client.post(REAUTHENTICATE, headers=tokens.headers, json={"code": current})
    assert renewed.status_code == 200, renewed.text
    replay = await client.post(REAUTHENTICATE, headers=tokens.headers, json={"code": current})
    assert field_errors(replay) == {("code", "incorrect")}
    recovery = await client.post(
        REAUTHENTICATE, headers=tokens.headers, json={"code": setup.recovery_codes[0]}
    )
    assert field_errors(recovery) == {("code", "incorrect")}


async def test_turning_mfa_off_with_real_tokens_needs_step_up(
    client: httpx.AsyncClient, settings: Settings, db_session: AsyncSession, member: Account
) -> None:
    setup = await enable_totp(db_session, settings, member.id)
    challenge = (
        await client.post(
            "/api/v1/auth/login", json={"identifier": member.email, "password": PASSWORD}
        )
    ).json()["challenge_token"]
    verified = await client.post(
        "/api/v1/auth/mfa/verify", json={"challenge_token": challenge, "code": code(setup.secret)}
    )
    headers = {"Authorization": f"Bearer {verified.json()['access_token']}"}
    session_id = verified.json()["session_id"]
    past = datetime.now(UTC) - timedelta(minutes=6)
    await db_session.execute(
        update(AuthSession).where(AuthSession.id == session_id).values(authenticated_at=past)
    )
    await db_session.commit()
    assert error_code(await client.delete("/api/v1/me/mfa", headers=headers)) == STEP_UP_REQUIRED
    renewed = await client.post(
        REAUTHENTICATE, headers=headers, json={"code": code(setup.secret, 1)}
    )
    assert renewed.status_code == 200, renewed.text
    assert (await client.delete("/api/v1/me/mfa", headers=headers)).status_code == 204


async def test_needs_a_password_or_a_code_and_a_signed_in_user(
    client: httpx.AsyncClient, member: Account
) -> None:
    assert error_code(await client.post(REAUTHENTICATE, json={"password": "x"}))[0] == 401
    tokens = await sign_in(client, member)
    neither = await client.post(REAUTHENTICATE, headers=tokens.headers, json={})
    assert field_errors(neither) == {("password", "required"), ("code", "required")}


async def test_an_admin_mfa_reset_needs_step_up_and_ends_every_session(
    client: httpx.AsyncClient,
    settings: Settings,
    db_session: AsyncSession,
    admin: Account,
    member: Account,
    organization_id: uuid.UUID,
) -> None:
    member_tokens = await sign_in(client, member)
    await enable_totp(db_session, settings, member.id)
    admin_tokens = await sign_in(client, admin)
    headers = admin_tokens.acting_in(organization_id)
    url = f"/api/v1/users/{member.id}/actions/reset-mfa"
    version = (await client.get(f"/api/v1/users/{member.id}", headers=headers)).json()["version"]

    await _age(db_session, admin_tokens, minutes=6)
    stale = await client.post(url, headers=headers, json={"version": version})
    assert error_code(stale) == STEP_UP_REQUIRED
    await client.post(REAUTHENTICATE, headers=admin_tokens.headers, json={"password": PASSWORD})
    reset = await client.post(url, headers=headers, json={"version": version})
    assert reset.status_code == 200, reset.text
    assert await _live(db_session, member) == set()
    assert error_code(await refresh(client, member_tokens.refresh_token))[0] == 401
