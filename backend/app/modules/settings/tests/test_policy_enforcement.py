"""The organizations' policies at sign-in, password change, and permission checks (D-074).

Password rules, history, expiry, and lockout follow the strictest policy among the account's
organizations, where one without its own policy counts with the defaults. MFA follows the
organization being acted in. Sign-in is real here; every account and password is synthetic.
"""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.auth.tests.api import login, sign_in
from app.modules.settings.models import PasswordPolicy
from app.modules.settings.services.policies import record_values
from app.modules.users.interface import User
from app.modules.users.tests.factories import PASSWORD, Account, passwords_for
from app.shared.services.account_policy import AccountPolicy
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code
from tests.support.http import access_client, signed_in_client

CHANGE = "/api/v1/me/password"
WRONG = "wrong-pass-phrase"


@pytest.fixture
async def signed_in(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[httpx.AsyncClient]:
    """Real sign-in, without rate limits: some tests fail sign-in on purpose."""
    unlimited = settings.model_copy(update={"rate_limits_enabled": False})
    async with signed_in_client(unlimited, db_session, GrantTable()) as test_client:
        yield test_client


@pytest.fixture
async def resolving(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[httpx.AsyncClient]:
    """The real resolver, with the test header in place of sign-in."""
    async with access_client(settings, db_session) as test_client:
        yield test_client


async def member_of(
    session: AsyncSession, settings: Settings, factories: AccessFactories, *orgs: AccessRecords
) -> Account:
    """An account with a password, holding each organization's unassigned role there."""
    user = await factories.users.with_password(session, passwords_for(settings))
    for records in orgs:
        await assign(session, user.id, records.role_id, records.organization_id)
    account = Account(user.id, user.email)
    await session.commit()
    return account


async def set_policy(session: AsyncSession, organization_id: uuid.UUID, **rules: Any) -> None:
    values = record_values(AccountPolicy(**rules))
    session.add(PasswordPolicy(organization_id=organization_id, **values))
    await session.commit()


async def change(
    client: httpx.AsyncClient, account: Account, new: str, current: str = PASSWORD
) -> httpx.Response:
    tokens = await sign_in(client, account, password=current)
    body = {"current_password": current, "new_password": new}
    return await client.post(CHANGE, headers=tokens.headers, json=body)


def refusal(response: httpx.Response) -> tuple[str, dict[str, Any]]:
    assert error_code(response) == (422, "validation_error")
    [detail] = response.json()["error"]["details"]
    assert detail["field"] == "new_password"
    return detail["code"], detail["params"]


async def test_a_new_password_meets_the_strictest_rules_of_every_organization(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    await set_policy(db_session, org_a.organization_id, min_length=14, require_digit=True)
    await set_policy(db_session, org_b.organization_id, min_length=16, require_symbol=True)
    account = await member_of(db_session, settings, factories, org_a, org_b)

    short = await change(signed_in, account, "amber-lake-7x")
    assert refusal(short) == ("too_short", {"min_length": 16})
    plain = await change(signed_in, account, "ambermeadowlarkfox")
    assert refusal(plain) == ("missing_characters", {"missing": ["digit", "symbol"]})
    accepted = await change(signed_in, account, "amber-meadow-lark-7")
    assert accepted.status_code == 204, accepted.text


async def test_an_organization_without_a_policy_counts_with_the_defaults(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    """A's policy allows ten characters; B has none, so SECURITY's twelve still apply."""
    await set_policy(db_session, org_a.organization_id, min_length=10)
    both = await member_of(db_session, settings, factories, org_a, org_b)
    response = await change(signed_in, both, "qz7-vbn-k2x")
    assert refusal(response) == ("too_short", {"min_length": 12})

    only_a = await member_of(db_session, settings, factories, org_a)
    assert (await change(signed_in, only_a, "qz7-vbn-k2x")).status_code == 204


async def test_the_history_follows_the_policy(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    """With a history of one, only the current password is remembered."""
    await set_policy(db_session, org_a.organization_id, history_count=1)
    account = await member_of(db_session, settings, factories, org_a)
    first, second = "copper-harbour-41", "violet-canyon-58"
    assert (await change(signed_in, account, first)).status_code == 204
    assert (await change(signed_in, account, second, current=first)).status_code == 204
    back = await change(signed_in, account, first, current=second)
    assert back.status_code == 204, back.text
    again = await change(signed_in, account, first, current=first)
    assert refusal(again) == ("password_reused", {})


async def test_the_lockout_follows_the_policy(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    await set_policy(db_session, org_a.organization_id, lockout_threshold=3, lockout_minutes=45)
    account = await member_of(db_session, settings, factories, org_a)
    for _ in range(3):
        failed = await login(signed_in, account.email, WRONG)
        assert error_code(failed) == (401, "invalid_credentials")
        rewind = User.last_failed_login_at - timedelta(minutes=2)
        statement = update(User).where(User.id == account.id).values(last_failed_login_at=rewind)
        await db_session.execute(statement)
        await db_session.commit()

    assert error_code(await login(signed_in, account.email)) == (401, "invalid_credentials")
    locked_until = await db_session.scalar(select(User.locked_until).where(User.id == account.id))
    assert locked_until is not None
    remaining = locked_until - datetime.now(UTC)
    assert timedelta(minutes=44) < remaining <= timedelta(minutes=45)


async def test_an_expired_password_must_be_changed_after_sign_in(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    await set_policy(db_session, org_a.organization_id, max_age_days=30)
    fresh = await member_of(db_session, settings, factories, org_a)
    expired = await member_of(db_session, settings, factories, org_a)
    old = datetime.now(UTC) - timedelta(days=31)
    statement = update(User).where(User.id == expired.id).values(password_changed_at=old)
    await db_session.execute(statement)
    await db_session.commit()

    assert (await login(signed_in, fresh.email)).json()["password_change_required"] is False
    response = await login(signed_in, expired.email)
    assert response.json()["password_change_required"] is True
    forced = select(User.must_change_password).where(User.id == expired.id)
    assert await db_session.scalar(forced) is True


async def test_mfa_is_required_where_the_organization_requires_it(
    resolving: httpx.AsyncClient,
    db_session: AsyncSession,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    """`org_a.user_id` holds `users.view` in A; give it B's role too."""
    await assign(db_session, org_a.user_id, org_b.role_id, org_b.organization_id)
    await set_policy(db_session, org_a.organization_id, mfa_required=True)
    in_a = Caller(org_a.user_id, org_a.organization_id)
    in_b = Caller(org_a.user_id, org_b.organization_id)

    refused = await resolving.get("/api/v1/users", headers=in_a.headers)
    assert error_code(refused) == (403, "mfa_enrollment_required")
    assert (await resolving.get("/api/v1/users", headers=in_b.headers)).status_code == 200

    enrolled = update(User).where(User.id == org_a.user_id).values(mfa_enabled=True)
    await db_session.execute(enrolled)
    await db_session.commit()
    assert (await resolving.get("/api/v1/users", headers=in_a.headers)).status_code == 200
