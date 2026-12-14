"""Backoff and the temporary lock through the API (SECURITY §3.9), without rate limits."""

import uuid
from datetime import timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import LoginEvent
from app.modules.auth.tests.api import login, sign_in
from app.modules.users.interface import User
from app.modules.users.tests.factories import Account
from tests.support.api import error_code
from tests.support.audit import security_events_of

WRONG = "wrong-pass-phrase"
LOCK_AFTER = 10  # SECURITY §3.9


async def _rewind(session: AsyncSession, user_id: uuid.UUID) -> None:
    """As if the backoff had passed."""
    statement = update(User).where(User.id == user_id, User.last_failed_login_at.is_not(None))
    await session.execute(
        statement.values(last_failed_login_at=User.last_failed_login_at - timedelta(minutes=2))
    )
    await session.commit()


async def test_locks_after_ten_failures_and_an_admin_can_unlock(
    unlimited_client: httpx.AsyncClient,
    db_session: AsyncSession,
    member: Account,
    admin: Account,
    organization_id: uuid.UUID,
) -> None:
    client = unlimited_client
    for _ in range(LOCK_AFTER):
        assert error_code(await login(client, member.email, WRONG)) == (401, "invalid_credentials")
        await _rewind(db_session, member.id)

    locked = await login(client, member.email)
    assert error_code(locked) == (401, "invalid_credentials")
    events = select(LoginEvent.event_type).where(
        LoginEvent.user_id == member.id, LoginEvent.event_type == "locked"
    )
    assert list((await db_session.execute(events)).scalars()) == ["locked"]

    admin_tokens = await sign_in(client, admin)
    headers = admin_tokens.acting_in(organization_id)
    version = (await client.get(f"/api/v1/users/{member.id}", headers=headers)).json()["version"]
    unlocked = await client.post(
        f"/api/v1/users/{member.id}/actions/unlock", headers=headers, json={"version": version}
    )
    assert unlocked.status_code == 200, unlocked.text
    assert (await login(client, member.email)).status_code == 200
    security = await security_events_of(db_session, member.id)
    assert security == ["account_locked", "account_unlocked"]


async def test_backoff_refuses_the_right_password_until_it_passes(
    unlimited_client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    for _ in range(5):
        await login(unlimited_client, member.email, WRONG)
    assert error_code(await login(unlimited_client, member.email)) == (401, "invalid_credentials")
    await _rewind(db_session, member.id)
    assert (await login(unlimited_client, member.email)).status_code == 200
