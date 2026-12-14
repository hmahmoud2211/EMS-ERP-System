"""The user's own MFA, `/api/v1/me/mfa`, and the administrator's reset (SECURITY §3.7)."""

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.users.models import MfaFactor, MfaRecoveryCode, User
from app.modules.users.services import recovery_codes
from app.modules.users.tests.factories import PASSWORD, Account
from app.modules.users.tests.mfa import code, decode_secret, enable_totp
from tests.support.access import STALE_AUTHENTICATION, TEST_USER_HEADER, Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import security_events_of
from tests.support.mailpit import emails_to, only_email_to

MFA = "/api/v1/me/mfa"


def _as(account: Account) -> dict[str, str]:
    return {TEST_USER_HEADER: str(account.id)}


async def _status(client: httpx.AsyncClient, account: Account) -> dict[str, object]:
    response = await client.get(MFA, headers=_as(account))
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


async def _enroll(client: httpx.AsyncClient, account: Account) -> bytes:
    started = await client.post(
        f"{MFA}/totp", headers=_as(account), json={"current_password": PASSWORD}
    )
    assert started.status_code == 200, started.text
    return decode_secret(started.json()["secret"])


async def test_enrolls_with_the_password_and_a_first_code(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    assert await _status(client, member) == {
        "enabled": False,
        "enrollment_pending": False,
        "recovery_codes_left": 0,
    }
    started = await client.post(
        f"{MFA}/totp", headers=_as(member), json={"current_password": PASSWORD}
    )
    assert started.status_code == 200, started.text
    assert started.headers["Cache-Control"] == "no-store"
    body = started.json()
    secret = decode_secret(body["secret"])
    assert body["otpauth_uri"].startswith(f"otpauth://totp/EMS%20ERP:{member.email}?secret=")
    stored = (await db_session.execute(select(MfaFactor.secret_encrypted))).scalars().all()
    assert all(secret not in value for value in stored)
    assert (await _status(client, member))["enrollment_pending"] is True

    wrong = await client.post(f"{MFA}/totp/confirm", headers=_as(member), json={"code": "000000"})
    assert field_errors(wrong) == {("code", "incorrect")}
    confirmed = await client.post(
        f"{MFA}/totp/confirm", headers=_as(member), json={"code": code(secret)}
    )
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.headers["Cache-Control"] == "no-store"
    codes = confirmed.json()["recovery_codes"]
    assert len(set(codes)) == 10
    assert await _status(client, member) == {
        "enabled": True,
        "enrollment_pending": False,
        "recovery_codes_left": 10,
    }
    assert (await client.get("/api/v1/me", headers=_as(member))).json()["mfa_enabled"] is True
    hashes = (await db_session.execute(select(MfaRecoveryCode.code_hash))).scalars().all()
    assert recovery_codes.hash_code(codes[0]) in hashes
    assert all(c.encode() not in hashes for c in codes)
    email = await only_email_to(member.email)
    assert email.subject == "Two-step verification is on for your EMS ERP account"
    assert await security_events_of(db_session, member.id) == ["mfa_enabled"]


async def test_enrolling_needs_the_password_and_happens_once(
    client: httpx.AsyncClient, settings: Settings, db_session: AsyncSession, member: Account
) -> None:
    wrong = await client.post(
        f"{MFA}/totp", headers=_as(member), json={"current_password": "wrong-pass-phrase"}
    )
    assert field_errors(wrong) == {("current_password", "incorrect")}
    not_started = await client.post(
        f"{MFA}/totp/confirm", headers=_as(member), json={"code": "123456"}
    )
    assert error_code(not_started) == (409, "users.mfa_enrollment_not_started")

    await enable_totp(db_session, settings, member.id)
    again = await client.post(
        f"{MFA}/totp", headers=_as(member), json={"current_password": PASSWORD}
    )
    assert error_code(again) == (409, "users.mfa_already_enabled")


async def test_starting_again_replaces_an_unconfirmed_enrollment(
    client: httpx.AsyncClient, member: Account
) -> None:
    first = await _enroll(client, member)
    second = await _enroll(client, member)
    stale = await client.post(
        f"{MFA}/totp/confirm", headers=_as(member), json={"code": code(first)}
    )
    assert field_errors(stale) == {("code", "incorrect")}
    fresh = await client.post(
        f"{MFA}/totp/confirm", headers=_as(member), json={"code": code(second)}
    )
    assert fresh.status_code == 200, fresh.text


async def test_new_recovery_codes_need_step_up_and_replace_the_old_ones(
    client: httpx.AsyncClient, settings: Settings, db_session: AsyncSession, member: Account
) -> None:
    setup = await enable_totp(db_session, settings, member.id)
    stale = await client.post(f"{MFA}/recovery-codes", headers=_as(member) | STALE_AUTHENTICATION)
    assert error_code(stale) == (403, "reauthentication_required")

    response = await client.post(f"{MFA}/recovery-codes", headers=_as(member))
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "no-store"
    new_codes = response.json()["recovery_codes"]
    assert set(new_codes).isdisjoint(setup.recovery_codes)
    hashes = set((await db_session.execute(select(MfaRecoveryCode.code_hash))).scalars())
    assert recovery_codes.hash_code(setup.recovery_codes[0]) not in hashes
    assert recovery_codes.hash_code(new_codes[0]) in hashes
    email = await only_email_to(member.email)
    assert email.subject == "New recovery codes for your EMS ERP account"
    events = await security_events_of(db_session, member.id)
    assert events == ["mfa_recovery_codes_regenerated"]


async def test_turning_mfa_off_needs_step_up_and_removes_everything(
    client: httpx.AsyncClient, settings: Settings, db_session: AsyncSession, member: Account
) -> None:
    await enable_totp(db_session, settings, member.id)
    stale = await client.delete(MFA, headers=_as(member) | STALE_AUTHENTICATION)
    assert error_code(stale) == (403, "reauthentication_required")

    assert (await client.delete(MFA, headers=_as(member))).status_code == 204
    assert await _status(client, member) == {
        "enabled": False,
        "enrollment_pending": False,
        "recovery_codes_left": 0,
    }
    for model in (MfaFactor, MfaRecoveryCode):
        count = select(func.count()).select_from(model).where(model.user_id == member.id)
        assert (await db_session.execute(count)).scalar_one() == 0
    email = await only_email_to(member.email)
    assert email.subject == "Two-step verification is off for your EMS ERP account"
    assert await security_events_of(db_session, member.id) == ["mfa_disabled"]
    again = await client.delete(MFA, headers=_as(member))
    assert error_code(again) == (409, "users.mfa_not_enabled")
    codes = await client.post(f"{MFA}/recovery-codes", headers=_as(member))
    assert error_code(codes) == (409, "users.mfa_not_enabled")


async def test_an_administrator_resets_mfa_with_step_up(
    client: httpx.AsyncClient,
    settings: Settings,
    db_session: AsyncSession,
    admin: Caller,
    member: Account,
) -> None:
    await enable_totp(db_session, settings, member.id)
    url = f"/api/v1/users/{member.id}/actions/reset-mfa"
    version = (await client.get(f"/api/v1/users/{member.id}", headers=admin.headers)).json()[
        "version"
    ]
    stale = await client.post(
        url, headers=admin.headers | STALE_AUTHENTICATION, json={"version": version}
    )
    assert error_code(stale) == (403, "reauthentication_required")

    response = await client.post(url, headers=admin.headers, json={"version": version})
    assert response.status_code == 200, response.text
    assert response.json()["mfa_enabled"] is False
    user = await db_session.get(User, member.id, populate_existing=True)
    assert user is not None
    assert user.updated_by_id == admin.user_id
    email = await only_email_to(member.email)
    assert email.subject == "An administrator turned off two-step verification"
    assert await security_events_of(db_session, member.id) == ["mfa_reset"]
    again = await client.post(
        url, headers=admin.headers, json={"version": response.json()["version"]}
    )
    assert error_code(again) == (409, "users.mfa_not_enabled")
    assert len(await emails_to(member.email, expected=0)) == 1
