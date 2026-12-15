"""The signed-in user's own account: `/api/v1/me` and `/api/v1/me/password` (SECURITY §3.5)."""

import uuid

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import PasswordHistory, User
from app.modules.users.services.passwords import Passwords
from app.modules.users.tests.factories import PASSWORD, Account
from app.shared.services.account_policy import DEFAULT_POLICY
from tests.support.access import TEST_USER_HEADER
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of
from tests.support.mailpit import emails_to, only_email_to

ME = "/api/v1/me"
PASSWORD_URL = f"{ME}/password"


def _as(account: Account) -> dict[str, str]:
    """Self-service routes need no active organization."""
    return {TEST_USER_HEADER: str(account.id)}


def _change(current: str, new: str) -> dict[str, str]:
    return {"current_password": current, "new_password": new}


async def test_reads_the_signed_in_account(client: httpx.AsyncClient, member: Account) -> None:
    response = await client.get(ME, headers=_as(member))
    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["email"], body["user_type"]) == (
        str(member.id),
        member.email,
        "internal",
    )
    assert "password_hash" not in body


async def test_me_needs_a_signed_in_user(client: httpx.AsyncClient) -> None:
    assert error_code(await client.get(ME)) == (401, "authentication_required")
    response = await client.post(PASSWORD_URL, json=_change(PASSWORD, "maple-river-stone-2"))
    assert error_code(response) == (401, "authentication_required")


async def test_changes_the_password_and_clears_a_forced_change(
    client: httpx.AsyncClient, db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    user = await db_session.get(User, member.id)
    assert user is not None
    user.must_change_password = True
    old_changed_at = user.password_changed_at
    await db_session.commit()

    response = await client.post(
        PASSWORD_URL, headers=_as(member), json=_change(PASSWORD, "maple-river-stone-2")
    )

    assert response.status_code == 204, response.text
    user = await db_session.get(User, member.id, populate_existing=True)
    assert user is not None
    assert user.password_hash is not None
    assert await passwords.verify(user.password_hash, "maple-river-stone-2")
    assert not user.must_change_password
    assert old_changed_at is not None
    assert user.password_changed_at is not None
    assert user.password_changed_at > old_changed_at
    assert await security_events_of(db_session, member.id) == ["password_changed"]


async def test_tells_the_owner_by_email(client: httpx.AsyncClient, member: Account) -> None:
    response = await client.post(
        PASSWORD_URL, headers=_as(member), json=_change(PASSWORD, "maple-river-stone-2")
    )
    assert response.status_code == 204, response.text
    email = await only_email_to(member.email)
    assert email.subject == "Your EMS ERP password was changed"
    assert "maple-river-stone-2" not in email.text + email.html


async def test_refuses_a_guessable_password(client: httpx.AsyncClient, member: Account) -> None:
    for guessable in ("Password123!", "qwertyuiop12", member.email.split(".")[0] + "-river-9"):
        response = await client.post(
            PASSWORD_URL, headers=_as(member), json=_change(PASSWORD, guessable)
        )
        assert field_errors(response) == {("new_password", "too_common")}, guessable
    assert await emails_to(member.email, expected=0) == []


async def test_needs_the_right_current_password(client: httpx.AsyncClient, member: Account) -> None:
    response = await client.post(
        PASSWORD_URL, headers=_as(member), json=_change("wrong-pass-phrase", "maple-river-stone-2")
    )
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {("current_password", "incorrect")}
    assert "wrong-pass-phrase" not in response.text


async def test_refuses_the_last_five_passwords(
    unlimited_client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    same = await unlimited_client.post(
        PASSWORD_URL, headers=_as(member), json=_change(PASSWORD, PASSWORD)
    )
    assert field_errors(same) == {("new_password", "password_reused")}

    current = PASSWORD
    for n in range(2, 7):
        new = f"maple-river-stone-{n}"
        response = await unlimited_client.post(
            PASSWORD_URL, headers=_as(member), json=_change(current, new)
        )
        assert response.status_code == 204, response.text
        current = new
    # The last five are stone-2 .. stone-6; the original password has been forgotten.
    recent = await unlimited_client.post(
        PASSWORD_URL, headers=_as(member), json=_change(current, "maple-river-stone-3")
    )
    assert field_errors(recent) == {("new_password", "password_reused")}
    count = select(func.count()).where(PasswordHistory.user_id == member.id)
    assert (await db_session.execute(count)).scalar_one() == DEFAULT_POLICY.history_count


async def test_new_passwords_follow_the_length_policy(
    client: httpx.AsyncClient, member: Account
) -> None:
    response = await client.post(
        PASSWORD_URL, headers=_as(member), json=_change(PASSWORD, "too-short")
    )
    assert field_errors(response) == {("new_password", "too_short")}


async def test_password_changes_are_rate_limited(
    client: httpx.AsyncClient, member: Account
) -> None:
    """A stolen access token can't be used to guess the password (5 attempts per 15 minutes)."""
    body = _change("wrong-pass-phrase", "maple-river-stone-2")
    for _ in range(5):
        response = await client.post(PASSWORD_URL, headers=_as(member), json=body)
        assert response.status_code == 422
    limited = await client.post(PASSWORD_URL, headers=_as(member), json=body)
    assert error_code(limited) == (429, "rate_limited")
    assert int(limited.headers["Retry-After"]) > 0


async def test_an_account_without_a_password_cannot_change_it(client: httpx.AsyncClient) -> None:
    """Test users created by the header authenticator have no password."""
    caller = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await client.post(
        PASSWORD_URL, headers=caller, json=_change(PASSWORD, "maple-river-stone-2")
    )
    assert field_errors(response) == {("current_password", "incorrect")}
