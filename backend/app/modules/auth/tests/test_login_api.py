"""Signing in (SECURITY §3.1, §3.2): identifiers, identical failures, and the login history."""

import uuid

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuthSession, LoginEvent
from app.modules.auth.tests.api import ME, failure_of, login, sign_in, tokens_of
from app.modules.employees.tests.api import link_account, set_status
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories
from app.modules.users.interface import User
from app.modules.users.tests.factories import PASSWORD, Account, Passwords, UserFactory
from tests.support.api import error_code, field_errors

WRONG = "wrong-pass-phrase"


async def _events(session: AsyncSession, **criteria: object) -> list[LoginEvent]:
    statement = select(LoginEvent).filter_by(**criteria).order_by(LoginEvent.occurred_at)
    return list((await session.execute(statement)).scalars())


async def test_signs_in_with_an_email_in_any_case(
    client: httpx.AsyncClient, member: Account
) -> None:
    response = await login(client, f"  {member.email.upper()} ")

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["token_type"], body["expires_in"]) == ("Bearer", 900)
    assert body["user"] == {
        "id": str(member.id),
        "email": member.email,
        "display_name": body["user"]["display_name"],
    }
    assert body["password_change_required"] is False
    assert PASSWORD not in response.text
    me = await client.get(ME, headers=tokens_of(response).headers)
    assert (me.status_code, me.json()["id"]) == (200, str(member.id))


async def test_signs_in_with_an_employee_code(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)

    response = await login(client, code.lower())
    assert response.status_code == 200, response.text
    assert response.json()["user"]["id"] == str(member.id)


async def test_former_employees_cannot_sign_in_with_their_code(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)
    await set_status(db_session, staff.employee_id, "left", left_on=JOINED_ON)
    response = await login(client, code)
    assert error_code(response) == (401, "invalid_credentials")
    # The email still works: the account, not the employment, decides (D-062).
    assert (await login(client, member.email)).status_code == 200


async def test_every_failure_looks_the_same(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    users: UserFactory,
    passwords: Passwords,
    member: Account,
) -> None:
    """Unknown account, wrong password, no password, unknown code: one answer (SECURITY §3.2)."""
    without_password = await users.create(db_session)
    email = without_password.email
    await db_session.commit()
    failures = [
        await login(client, member.email, WRONG),
        await login(client, f"nobody-{uuid.uuid7()}@example.test"),
        await login(client, email),
        await login(client, f"SYN-{uuid.uuid7().hex[-12:]}"),
    ]
    first = failure_of(failures[0])
    assert first["status"] == 401
    assert first["error"]["code"] == "invalid_credentials"
    assert all(failure_of(response) == first for response in failures)
    assert {tuple(sorted(r.headers.keys())) for r in failures} == {
        tuple(sorted(failures[0].headers.keys()))
    }


async def test_a_suspended_account_is_told_only_after_the_right_password(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    await db_session.commit()
    assert error_code(await login(client, member.email, WRONG)) == (401, "invalid_credentials")
    assert error_code(await login(client, member.email)) == (403, "account_suspended")


async def test_records_every_attempt_without_secrets(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    device_id = uuid.uuid7()
    headers = {"User-Agent": "SyntheticTestAgent/1.0", "X-Client-Platform": "ios"}
    await login(client, member.email, WRONG, headers=headers)
    nobody = f"nobody-{uuid.uuid7()}@example.test"
    await login(client, nobody, headers=headers)
    tokens = await sign_in(client, member, device_id=str(device_id), headers=headers)

    failure, success = await _events(db_session, user_id=member.id)
    assert (failure.event_type, failure.failure_reason) == ("login_failure", "wrong_password")
    assert (success.event_type, success.session_id, success.device_id) == (
        "login_success",
        tokens.session_id,
        device_id,
    )
    assert success.identifier_masked == f"{member.email[0]}***@example.test"
    assert success.user_agent == "SyntheticTestAgent/1.0"
    assert str(success.ip_address).startswith("198.")
    (unknown,) = await _events(db_session, user_id=None, failure_reason="unknown_account")
    assert (unknown.user_id, unknown.failure_reason) == (None, "unknown_account")
    for event in (failure, success, unknown):
        assert PASSWORD not in str(vars(event))
        assert WRONG not in str(vars(event))


async def test_the_session_remembers_the_device(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    headers = {"X-Client-Platform": "Android", "X-Client-Version": "1.4.0"}
    tokens = await sign_in(client, member, device_name="Synthetic Phone", headers=headers)
    session = await db_session.get(AuthSession, tokens.session_id)
    assert session is not None
    assert (session.platform, session.app_version, session.device_name) == (
        "android",
        "1.4.0",
        "Synthetic Phone",
    )
    assert session.expires_at - session.created_at > session.last_seen_at - session.created_at


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"identifier": "someone@example.test"}, {("password", "required")}),
        ({"password": PASSWORD}, {("identifier", "required")}),
        (
            {"identifier": "a@example.test", "password": PASSWORD, "role": "admin"},
            {("role", "unknown_field")},
        ),
    ],
    ids=["no-password", "no-identifier", "extra-field"],
)
async def test_validates_the_request(
    client: httpx.AsyncClient, body: dict[str, str], expected: set[object]
) -> None:
    response = await client.post("/api/v1/auth/login", json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == expected
