"""Refresh rotation and reuse detection (SECURITY §3.4)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuthSession, LoginEvent, RefreshToken
from app.modules.auth.services.tokens import hash_token
from app.modules.auth.tests.api import ME, refresh, sign_in, tokens_of
from app.modules.users.interface import User
from app.modules.users.tests.factories import Account
from tests.support.api import error_code
from tests.support.audit import security_events_of


async def _token_row(session: AsyncSession, token: str) -> RefreshToken:
    statement = select(RefreshToken).where(RefreshToken.token_hash == hash_token(token))
    return (await session.execute(statement.execution_options(populate_existing=True))).scalar_one()


async def _session_row(session: AsyncSession, session_id: uuid.UUID) -> AuthSession:
    row = await session.get(AuthSession, session_id, populate_existing=True)
    assert row is not None
    return row


async def _assert_session_revoked(
    client: httpx.AsyncClient, db_session: AsyncSession, session_id: uuid.UUID, access: str
) -> None:
    row = await _session_row(db_session, session_id)
    assert (row.revoked_reason, row.revoked_at is not None) == ("reuse_detected", True)
    me = await client.get(ME, headers={"Authorization": f"Bearer {access}"})
    assert error_code(me) == (401, "token_invalid")


async def test_rotates_the_refresh_token(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    first = await sign_in(client, member)
    second = tokens_of(await refresh(client, first.refresh_token))

    assert second.session_id == first.session_id
    assert second.refresh_token != first.refresh_token
    assert second.access_token != first.access_token
    old = await _token_row(db_session, first.refresh_token)
    new = await _token_row(db_session, second.refresh_token)
    assert old.used_at is not None
    assert new.rotated_from_id == old.id
    assert (await client.get(ME, headers=second.headers)).status_code == 200


async def test_only_the_hash_of_a_refresh_token_is_stored(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    row = await _token_row(db_session, tokens.refresh_token)
    assert len(row.token_hash) == 32
    assert tokens.refresh_token.encode() not in row.token_hash


async def test_a_lost_response_can_be_retried_within_thirty_seconds(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    """The client never received T2, so it sends T1 again: T2 is replaced by T3."""
    first = await sign_in(client, member)
    lost = tokens_of(await refresh(client, first.refresh_token))
    retried = tokens_of(await refresh(client, first.refresh_token))

    assert retried.refresh_token != lost.refresh_token
    assert (await _token_row(db_session, lost.refresh_token)).revoked_at is not None
    assert (await client.get(ME, headers=retried.headers)).status_code == 200
    # The lost token turning up later means it was copied.
    assert error_code(await refresh(client, lost.refresh_token)) == (401, "token_invalid")
    await _assert_session_revoked(client, db_session, first.session_id, retried.access_token)


async def test_replaying_a_used_token_revokes_the_whole_session(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    first = await sign_in(client, member)
    second = tokens_of(await refresh(client, first.refresh_token))
    third = tokens_of(await refresh(client, second.refresh_token))

    replay = await refresh(client, first.refresh_token)

    assert error_code(replay) == (401, "token_invalid")
    await _assert_session_revoked(client, db_session, first.session_id, third.access_token)
    assert error_code(await refresh(client, third.refresh_token)) == (401, "token_invalid")
    events = select(LoginEvent.event_type).where(LoginEvent.session_id == first.session_id)
    assert "token_reuse" in list((await db_session.execute(events)).scalars())
    assert await security_events_of(db_session, member.id) == ["token_reuse"]


async def test_a_replay_after_thirty_seconds_revokes_the_session(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    first = await sign_in(client, member)
    second = tokens_of(await refresh(client, first.refresh_token))
    used = await _token_row(db_session, first.refresh_token)
    statement = update(RefreshToken).where(RefreshToken.id == used.id)
    await db_session.execute(statement.values(used_at=datetime.now(UTC) - timedelta(seconds=31)))
    await db_session.commit()

    assert error_code(await refresh(client, first.refresh_token)) == (401, "token_invalid")
    await _assert_session_revoked(client, db_session, first.session_id, second.access_token)


async def test_an_unknown_token_is_invalid(client: httpx.AsyncClient) -> None:
    response = await refresh(client, "synthetic-unknown-refresh-token")
    assert error_code(response) == (401, "token_invalid")


async def test_an_expired_token_is_refused_without_ending_the_session(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    row = await _token_row(db_session, tokens.refresh_token)
    past = datetime.now(UTC) - timedelta(seconds=1)
    await db_session.execute(
        update(RefreshToken).where(RefreshToken.id == row.id).values(expires_at=past)
    )
    await db_session.commit()
    assert error_code(await refresh(client, tokens.refresh_token)) == (401, "token_invalid")
    assert (await _session_row(db_session, tokens.session_id)).revoked_at is None


async def test_idle_and_expired_sessions_cannot_refresh(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    idle = await sign_in(client, member)
    expired = await sign_in(client, member)
    now = datetime.now(UTC)
    await db_session.execute(
        update(AuthSession)
        .where(AuthSession.id == idle.session_id)
        .values(last_seen_at=now - timedelta(days=31))
    )
    await db_session.execute(
        update(AuthSession)
        .where(AuthSession.id == expired.session_id)
        .values(expires_at=now - timedelta(seconds=1))
    )
    await db_session.commit()
    assert error_code(await refresh(client, idle.refresh_token)) == (401, "token_invalid")
    assert error_code(await refresh(client, expired.refresh_token)) == (401, "token_invalid")
    assert error_code(await client.get(ME, headers=expired.headers)) == (401, "token_invalid")


async def test_a_suspended_account_cannot_refresh(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    await db_session.commit()
    assert error_code(await refresh(client, tokens.refresh_token)) == (403, "account_suspended")
