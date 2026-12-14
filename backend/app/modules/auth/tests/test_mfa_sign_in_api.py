"""Signing in with MFA (SECURITY §3.2, §3.7): the challenge, TOTP, replay, and recovery codes."""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.auth.models import AuthSession, LoginEvent, MfaChallenge
from app.modules.auth.tests.api import ME, login, tokens_of
from app.modules.users.interface import User
from app.modules.users.tests.factories import Account
from app.modules.users.tests.mfa import MfaSetup, code, enable_totp
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of
from tests.support.mailpit import only_email_to

VERIFY = "/api/v1/auth/mfa/verify"
CHALLENGE_INVALID = (401, "auth.mfa_challenge_invalid")


@pytest.fixture
async def mfa(db_session: AsyncSession, settings: Settings, member: Account) -> MfaSetup:
    return await enable_totp(db_session, settings, member.id)


async def _challenge(client: httpx.AsyncClient, account: Account, **extra: Any) -> str:
    response = await login(client, account.email, **extra)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {
        "mfa_required": True,
        "challenge_token": body["challenge_token"],
        "expires_in": 300,
    }
    return str(body["challenge_token"])


async def _verify(client: httpx.AsyncClient, challenge: str, value: str) -> httpx.Response:
    return await client.post(VERIFY, json={"challenge_token": challenge, "code": value})


async def test_a_right_password_asks_for_a_code_then_signs_in(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    challenge = await _challenge(client, member, device_name="Synthetic phone")
    response = await _verify(client, challenge, code(mfa.secret))
    tokens = tokens_of(response)
    body = response.json()
    assert (body["mfa_required"], body["user"]["id"]) == (False, str(member.id))
    assert (await client.get(ME, headers=tokens.headers)).status_code == 200
    auth_session = await db_session.get(AuthSession, tokens.session_id)
    assert auth_session is not None
    assert auth_session.mfa_verified_at is not None
    assert auth_session.device_name == "Synthetic phone"
    events = select(LoginEvent.event_type).where(LoginEvent.user_id == member.id)
    recorded = (await db_session.execute(events.order_by(LoginEvent.occurred_at))).scalars().all()
    assert list(recorded) == ["mfa_required", "login_success"]
    # The challenge is spent.
    assert error_code(await _verify(client, challenge, code(mfa.secret, 1))) == CHALLENGE_INVALID


async def test_a_totp_code_is_never_accepted_twice(
    client: httpx.AsyncClient, member: Account, mfa: MfaSetup
) -> None:
    current = code(mfa.secret)
    tokens_of(await _verify(client, await _challenge(client, member), current))
    replayed = await _verify(client, await _challenge(client, member), current)
    assert error_code(replayed) == (401, "invalid_credentials")
    # An earlier step is refused too; the next one still works.
    older = await _verify(client, await _challenge(client, member), code(mfa.secret, -1))
    assert error_code(older) == (401, "invalid_credentials")
    tokens_of(await _verify(client, await _challenge(client, member), code(mfa.secret, 1)))


async def test_a_recovery_code_works_once_and_the_owner_is_told(
    unlimited_client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    client = unlimited_client
    recovery = mfa.recovery_codes[3].lower().replace("-", " ")
    tokens_of(await _verify(client, await _challenge(client, member), recovery))
    email = await only_email_to(member.email)
    assert email.subject == "A recovery code was used for your EMS ERP account"
    assert "9 codes left" in email.text
    again = await _verify(client, await _challenge(client, member), recovery)
    assert error_code(again) == (401, "invalid_credentials")
    events = await security_events_of(db_session, member.id)
    assert events.count("mfa_recovery_code_used") == 1


async def test_five_wrong_codes_end_the_challenge(
    unlimited_client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    client = unlimited_client
    challenge = await _challenge(client, member)
    for _ in range(5):
        assert error_code(await _verify(client, challenge, "000000")) == (
            401,
            "invalid_credentials",
        )
    assert error_code(await _verify(client, challenge, code(mfa.secret))) == CHALLENGE_INVALID
    failures = select(LoginEvent).where(
        LoginEvent.user_id == member.id, LoginEvent.event_type == "mfa_failure"
    )
    assert len((await db_session.execute(failures)).scalars().all()) == 5


async def test_codes_are_limited_per_user(
    client: httpx.AsyncClient, member: Account, mfa: MfaSetup
) -> None:
    # Five wrong codes over two challenges: the limit counts the user, not the challenge.
    for wrong in (3, 2):
        challenge = await _challenge(client, member)
        for _ in range(wrong):
            assert error_code(await _verify(client, challenge, "000000"))[0] == 401
    assert error_code(await _verify(client, challenge, code(mfa.secret))) == (429, "rate_limited")


async def test_expired_replaced_and_unknown_challenges_are_refused(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    older = await _challenge(client, member)
    newer = await _challenge(client, member)
    assert error_code(await _verify(client, older, code(mfa.secret))) == CHALLENGE_INVALID
    past = datetime.now(UTC) - timedelta(seconds=1)
    await db_session.execute(
        update(MfaChallenge).where(MfaChallenge.user_id == member.id).values(expires_at=past)
    )
    await db_session.commit()
    assert error_code(await _verify(client, newer, code(mfa.secret))) == CHALLENGE_INVALID
    assert error_code(await _verify(client, "not-a-challenge", "123456")) == CHALLENGE_INVALID


async def test_a_suspension_in_between_stops_the_sign_in(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    challenge = await _challenge(client, member)
    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    await db_session.commit()
    response = await _verify(client, challenge, code(mfa.secret))
    assert error_code(response) == (403, "account_suspended")


async def test_a_forced_password_change_carries_through(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account, mfa: MfaSetup
) -> None:
    await db_session.execute(
        update(User).where(User.id == member.id).values(must_change_password=True)
    )
    await db_session.commit()
    response = await _verify(client, await _challenge(client, member), code(mfa.secret))
    assert response.json()["password_change_required"] is True


async def test_validates_the_request(client: httpx.AsyncClient) -> None:
    missing = await client.post(VERIFY, json={"challenge_token": "x"})
    assert field_errors(missing) == {("code", "required")}
    short = await client.post(VERIFY, json={"challenge_token": "x", "code": "123"})
    assert field_errors(short) == {("code", "too_short")}
