"""Verifying the account's email address, end to end through Mailpit (SECURITY §3.6)."""

from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import EmailVerificationToken
from app.modules.auth.tests.api import ME, Tokens, sign_in
from app.modules.users.interface import User
from app.modules.users.tests.factories import Account
from tests.support.api import error_code, field_errors
from tests.support.mailpit import emails_to, only_email_to

REQUEST = "/api/v1/me/email-verification"
CONFIRM = "/api/v1/auth/email-verification/confirm"


async def _request(client: httpx.AsyncClient, tokens: Tokens) -> httpx.Response:
    return await client.post(REQUEST, headers=tokens.headers)


async def _confirm(client: httpx.AsyncClient, token: str) -> httpx.Response:
    return await client.post(CONFIRM, json={"token": token})


async def _verified_at(client: httpx.AsyncClient, tokens: Tokens) -> str | None:
    me = await client.get(ME, headers=tokens.headers)
    value: str | None = me.json()["email_verified_at"]
    return value


async def test_the_emailed_link_verifies_the_address(
    client: httpx.AsyncClient, member: Account
) -> None:
    tokens = await sign_in(client, member)
    assert await _verified_at(client, tokens) is None

    response = await _request(client, tokens)
    assert (response.status_code, response.content) == (202, b"")
    email = await only_email_to(member.email)
    assert email.subject == "Verify your EMS ERP email address"
    assert email.link().startswith("emserp://verify-email?token=")
    assert "24 hours" in email.text

    # The link works without signing in, on any device.
    assert (await _confirm(client, email.token())).status_code == 204
    assert await _verified_at(client, tokens) is not None
    again = await _request(client, tokens)
    assert error_code(again) == (409, "auth.email_already_verified")


async def test_a_link_works_once_and_only_the_newest(
    client: httpx.AsyncClient, member: Account
) -> None:
    tokens = await sign_in(client, member)
    await _request(client, tokens)
    await _request(client, tokens)
    newest, older = await emails_to(member.email, expected=2)
    invalid = (400, "auth.verification_token_invalid")
    assert error_code(await _confirm(client, older.token())) == invalid
    assert (await _confirm(client, newest.token())).status_code == 204
    assert error_code(await _confirm(client, newest.token())) == invalid


async def test_a_link_for_an_earlier_address_is_refused(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    await _request(client, tokens)
    token = (await only_email_to(member.email)).token()
    changed = f"changed.{member.id.hex}@example.test"
    await db_session.execute(update(User).where(User.id == member.id).values(email=changed))
    await db_session.commit()
    assert error_code(await _confirm(client, token)) == (400, "auth.verification_token_invalid")
    assert await _verified_at(client, tokens) is None


async def test_an_expired_link_is_refused(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    await _request(client, tokens)
    token = (await only_email_to(member.email)).token()
    past = datetime.now(UTC) - timedelta(seconds=1)
    statement = update(EmailVerificationToken).where(EmailVerificationToken.user_id == member.id)
    await db_session.execute(statement.values(expires_at=past))
    await db_session.commit()
    assert error_code(await _confirm(client, token)) == (400, "auth.verification_token_invalid")


async def test_the_email_is_in_the_account_language(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await db_session.execute(update(User).where(User.id == member.id).values(preferred_locale="ar"))
    await db_session.commit()
    await _request(client, await sign_in(client, member))
    email = await only_email_to(member.email)
    assert (email.subject, email.language) == ("تحقق من بريدك الإلكتروني في EMS ERP", "ar")
    assert 'dir="rtl"' in email.html


async def test_needs_a_signed_in_user_and_limits_requests(
    client: httpx.AsyncClient, member: Account
) -> None:
    assert error_code(await client.post(REQUEST))[0] == 401
    tokens = await sign_in(client, member)
    for _ in range(3):
        assert (await _request(client, tokens)).status_code == 202
    assert error_code(await _request(client, tokens)) == (429, "rate_limited")


async def test_validates_the_confirmation(client: httpx.AsyncClient) -> None:
    assert field_errors(await client.post(CONFIRM, json={})) == {("token", "required")}
    invalid = await _confirm(client, "not-a-token")
    assert error_code(invalid) == (400, "auth.verification_token_invalid")
