"""Password reset by email, end to end through Mailpit (SECURITY §3.6)."""

from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import LoginEvent, PasswordResetToken
from app.modules.auth.tests.api import ME, login, refresh, sign_in
from app.modules.employees.tests.api import link_account
from app.modules.employees.tests.factories import StaffFactories
from app.modules.users.interface import User
from app.modules.users.tests.factories import PASSWORD, Account
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of
from tests.support.mailpit import emails_to, only_email_to

REQUEST = "/api/v1/auth/password-reset/request"
CONFIRM = "/api/v1/auth/password-reset/confirm"
NEW_PASSWORD = "maple-river-stone-9"


async def _request(client: httpx.AsyncClient, identifier: str) -> httpx.Response:
    return await client.post(REQUEST, json={"identifier": identifier})


async def _confirm(
    client: httpx.AsyncClient, token: str, password: str = NEW_PASSWORD
) -> httpx.Response:
    return await client.post(CONFIRM, json={"token": token, "new_password": password})


async def test_the_emailed_link_sets_a_new_password_and_signs_out_every_device(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    before = await sign_in(client, member)

    response = await _request(client, member.email.upper())
    assert (response.status_code, response.content) == (202, b"")
    email = await only_email_to(member.email)
    assert (email.subject, email.language) == ("Reset your EMS ERP password", "en")
    assert email.link().startswith("emserp://reset-password?token=")
    assert "30 minutes" in email.text

    assert (await _confirm(client, email.token())).status_code == 204
    assert error_code(await refresh(client, before.refresh_token))[0] == 401
    assert (await client.get(ME, headers=before.headers)).status_code == 401
    assert error_code(await login(client, member.email, PASSWORD)) == (401, "invalid_credentials")
    after = await sign_in(client, member, password=NEW_PASSWORD)
    me = (await client.get(ME, headers=after.headers)).json()
    # The link reached the account's inbox, so the address is verified too.
    assert me["email_verified_at"] is not None
    # Then the owner is told the password changed.
    notices = await emails_to(member.email, expected=2)
    assert notices[0].subject == "Your EMS ERP password was changed"
    assert await security_events_of(db_session, member.id) == ["password_reset"]


async def test_a_link_works_once(client: httpx.AsyncClient, member: Account) -> None:
    await _request(client, member.email)
    token = (await only_email_to(member.email)).token()
    assert (await _confirm(client, token)).status_code == 204
    again = await _confirm(client, token, "cedar-valley-brook-4")
    assert error_code(again) == (400, "auth.reset_token_invalid")


async def test_only_the_newest_link_works(client: httpx.AsyncClient, member: Account) -> None:
    await _request(client, member.email)
    await _request(client, member.email)
    newest, older = await emails_to(member.email, expected=2)
    assert error_code(await _confirm(client, older.token())) == (400, "auth.reset_token_invalid")
    assert (await _confirm(client, newest.token())).status_code == 204


async def test_an_expired_link_is_refused(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await _request(client, member.email)
    token = (await only_email_to(member.email)).token()
    past = datetime.now(UTC) - timedelta(seconds=1)
    statement = update(PasswordResetToken).where(PasswordResetToken.user_id == member.id)
    await db_session.execute(statement.values(expires_at=past))
    await db_session.commit()
    assert error_code(await _confirm(client, token)) == (400, "auth.reset_token_invalid")


async def test_a_refused_password_leaves_the_link_usable(
    client: httpx.AsyncClient, member: Account
) -> None:
    await _request(client, member.email)
    token = (await only_email_to(member.email)).token()
    common = await _confirm(client, token, "Password123!")
    assert field_errors(common) == {("new_password", "too_common")}
    assert (await _confirm(client, token)).status_code == 204

    # A reset follows the history rule too.
    await _request(client, member.email)
    newest = (await emails_to(member.email, expected=3))[0]
    reused = await _confirm(client, newest.token())
    assert field_errors(reused) == {("new_password", "password_reused")}


async def test_answers_the_same_for_unknown_and_suspended_accounts_and_sends_nothing(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    known = await _request(client, member.email)
    unknown = await _request(client, f"nobody.{member.id.hex}@example.test")
    assert (unknown.status_code, unknown.content) == (known.status_code, known.content)
    assert (await only_email_to(member.email)).subject

    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    await db_session.commit()
    suspended = await _request(client, member.email)
    assert (suspended.status_code, suspended.content) == (202, b"")
    assert len(await emails_to(member.email, expected=0)) == 1


async def test_a_suspended_account_cannot_use_an_earlier_link(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await _request(client, member.email)
    token = (await only_email_to(member.email)).token()
    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    await db_session.commit()
    assert error_code(await _confirm(client, token)) == (400, "auth.reset_token_invalid")


async def test_works_with_an_employee_code_and_unlocks_the_account(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)
    locked = {"locked_until": datetime.now(UTC) + timedelta(minutes=10), "failed_login_count": 10}
    await db_session.execute(update(User).where(User.id == member.id).values(**locked))
    await db_session.commit()

    assert (await _request(client, code.lower())).status_code == 202
    assert (await _confirm(client, (await only_email_to(member.email)).token())).status_code == 204
    assert (await login(client, member.email, NEW_PASSWORD)).status_code == 200


async def test_the_email_is_in_the_account_language(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await db_session.execute(update(User).where(User.id == member.id).values(preferred_locale="ar"))
    await db_session.commit()
    await _request(client, member.email)
    email = await only_email_to(member.email)
    assert (email.subject, email.language) == ("إعادة تعيين كلمة مرور EMS ERP", "ar")
    assert 'dir="rtl"' in email.html
    assert "30 دقيقة" in email.text


async def test_records_the_request_and_the_reset_without_the_token(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await _request(client, member.email)
    token = (await only_email_to(member.email)).token()
    await _confirm(client, token)
    statement = select(LoginEvent).where(LoginEvent.user_id == member.id)
    events = list((await db_session.execute(statement.order_by(LoginEvent.occurred_at))).scalars())
    assert [event.event_type for event in events] == ["password_reset_requested", "password_reset"]
    assert events[0].identifier_masked == f"s***@{member.email.split('@')[1]}"
    stored = (await db_session.execute(select(PasswordResetToken.token_hash))).scalars().all()
    assert token.encode() not in stored


async def test_asking_too_often_is_rate_limited(client: httpx.AsyncClient, member: Account) -> None:
    for _ in range(3):
        assert (await _request(client, member.email)).status_code == 202
    assert error_code(await _request(client, member.email)) == (429, "rate_limited")
    assert len(await emails_to(member.email, expected=3)) == 3


async def test_validates_the_request(client: httpx.AsyncClient) -> None:
    assert field_errors(await client.post(REQUEST, json={})) == {("identifier", "required")}
    missing = await client.post(CONFIRM, json={"token": "x"})
    assert field_errors(missing) == {("new_password", "required")}
    short = await _confirm(client, "x", "short")
    assert ("new_password", "too_short") in field_errors(short)
    assert error_code(await _confirm(client, "not-a-token")) == (400, "auth.reset_token_invalid")
