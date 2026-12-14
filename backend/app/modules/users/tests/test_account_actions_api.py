"""Account actions: suspend, reactivate, unlock, and end sessions (SECURITY §3.5, §3.9).

That suspending ends sessions, and that suspended accounts can't sign in, is tested with real
sessions in the `auth` tests.
"""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from app.modules.users.tests.api import act, read
from app.modules.users.tests.endpoints import USERS
from app.modules.users.tests.factories import Account
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of


async def _set(session: AsyncSession, user_id: uuid.UUID, **values: object) -> None:
    await session.execute(update(User).where(User.id == user_id).values(**values))
    await session.commit()


async def test_suspends_with_a_reason_and_reactivates(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    suspended = await act(client, admin, member.id, "suspend", reason="Synthetic: left the group")
    assert suspended.status_code == 200, suspended.text
    assert (suspended.json()["status"], suspended.json()["suspended_reason"]) == (
        "suspended",
        "Synthetic: left the group",
    )
    again = await act(client, admin, member.id, "suspend", reason="Synthetic")
    assert error_code(again) == (409, "invalid_state_transition")

    reactivated = await act(client, admin, member.id, "reactivate")
    assert (reactivated.json()["status"], reactivated.json()["suspended_reason"]) == (
        "active",
        None,
    )
    again = await act(client, admin, member.id, "reactivate")
    assert error_code(again) == (409, "invalid_state_transition")
    events = await security_events_of(db_session, member.id)
    assert events == ["account_suspended", "account_reactivated"]


async def test_a_suspension_needs_a_reason(
    client: httpx.AsyncClient, admin: Caller, member: Account
) -> None:
    url = f"{USERS}/{member.id}/actions/suspend"
    response = await client.post(url, headers=admin.headers, json={"version": 1, "reason": " "})
    assert field_errors(response) == {("reason", "too_short")}


async def test_nobody_suspends_their_own_account(client: httpx.AsyncClient, admin: Caller) -> None:
    """The caller's own account exists once they have made a request (`ensure_test_user`)."""
    await read(client, admin, admin.user_id)
    response = await act(client, admin, admin.user_id, "suspend", reason="Synthetic")
    assert error_code(response) == (409, "users.self_suspension")


async def test_unlocks_a_locked_account(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    now = datetime.now(UTC)
    await _set(
        db_session,
        member.id,
        locked_until=now + timedelta(minutes=10),
        failed_login_count=0,
        last_failed_login_at=now,
    )
    response = await act(client, admin, member.id, "unlock")
    assert response.status_code == 200, response.text
    assert response.json()["locked_until"] is None
    user = await db_session.get(User, member.id)
    assert user is not None
    assert (user.failed_login_count, user.last_failed_login_at) == (0, None)
    assert await security_events_of(db_session, member.id) == ["account_unlocked"]


async def test_unlock_also_clears_a_backoff(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    await _set(db_session, member.id, failed_login_count=7, last_failed_login_at=datetime.now(UTC))
    assert (await act(client, admin, member.id, "unlock")).status_code == 200


async def test_an_account_that_is_not_locked_cannot_be_unlocked(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    expired = datetime.now(UTC) - timedelta(minutes=1)
    await _set(db_session, member.id, locked_until=expired, failed_login_count=4)
    response = await act(client, admin, member.id, "unlock")
    assert error_code(response) == (409, "invalid_state_transition")


async def test_ending_the_sessions_of_an_unknown_account_is_not_found(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    url = f"{USERS}/{uuid.uuid7()}/actions/revoke-sessions"
    assert error_code(await client.post(url, headers=admin.headers)) == (404, "not_found")
