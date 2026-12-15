"""The signed-in user's own account: `/api/v1/me` and `/api/v1/me/password` (SECURITY §3.5)."""

import uuid

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import PasswordHistory, User
from app.modules.users.services.passwords import Passwords
from app.modules.users.tests.factories import PASSWORD, Account
from app.shared.models.audit import ACCOUNT_ENTITY, AuditEvent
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


# The user's own contact details and preferences: `PATCH /me` (PERMISSIONS §2, D-083).

PREFERENCES = {
    "phone": "+20 100 000 0000",
    "preferred_locale": "ar",
    "timezone": "Africa/Cairo",
    "theme_preference": "dark",
}


async def test_updates_the_phone_and_preferences(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    before = (await client.get(ME, headers=_as(member))).json()

    response = await client.patch(
        ME, headers=_as(member), json={"version": before["version"], **PREFERENCES}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert {key: body[key] for key in PREFERENCES} == PREFERENCES
    assert body["version"] == before["version"] + 1
    assert (await client.get(ME, headers=_as(member))).json() == body
    statement = (
        select(AuditEvent.action, AuditEvent.changes)
        .where(AuditEvent.entity_type == ACCOUNT_ENTITY, AuditEvent.entity_id == member.id)
        .order_by(AuditEvent.chain_seq)
    )
    events = [tuple(row) for row in await db_session.execute(statement)]
    assert events[-1][0] == "users.user.updated"
    assert events[-1][1]["after"] == PREFERENCES


async def test_changes_only_what_was_sent_and_null_clears(
    client: httpx.AsyncClient, member: Account
) -> None:
    first = await client.patch(ME, headers=_as(member), json={"version": 1, **PREFERENCES})
    assert first.status_code == 200, first.text

    response = await client.patch(
        ME, headers=_as(member), json={"version": 2, "theme_preference": None}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["theme_preference"] is None
    assert (body["phone"], body["timezone"]) == (PREFERENCES["phone"], PREFERENCES["timezone"])


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"timezone": "Mars/Olympus"}, {("timezone", "invalid_format")}),
        ({"theme_preference": "sepia"}, {("theme_preference", "invalid_choice")}),
        ({"preferred_locale": "fr"}, {("preferred_locale", "invalid_choice")}),
        ({"phone": "call me"}, {("phone", "invalid_format")}),
        ({"display_name": "Someone Else"}, {("display_name", "unknown_field")}),
        ({"email": "someone.else@example.test"}, {("email", "unknown_field")}),
        ({"must_change_password": False}, {("must_change_password", "unknown_field")}),
    ],
    ids=["timezone", "theme", "locale", "phone", "name", "email", "forced-change"],
)
async def test_refuses_invalid_values_and_the_administrators_fields(
    client: httpx.AsyncClient, member: Account, changes: dict[str, object], expected: set[object]
) -> None:
    response = await client.patch(ME, headers=_as(member), json={"version": 1, **changes})
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == expected


async def test_refuses_a_stale_version(client: httpx.AsyncClient, member: Account) -> None:
    response = await client.patch(ME, headers=_as(member), json={"version": 7, "phone": None})
    assert error_code(response) == (409, "version_conflict")


async def test_updating_needs_a_signed_in_user(client: httpx.AsyncClient) -> None:
    response = await client.patch(ME, json={"version": 1, "theme_preference": "dark"})
    assert error_code(response) == (401, "authentication_required")
