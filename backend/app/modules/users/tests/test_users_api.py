"""Account administration: create, read, list, and update (`/api/v1/users`, D-064)."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import PasswordHistory, User
from app.modules.users.services.passwords import Passwords
from app.modules.users.tests.endpoints import USERS, new_account
from app.modules.users.tests.factories import Account, UserFactory
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

SECRET_FIELDS = {"password", "password_hash"}


async def test_creates_an_internal_account_that_must_change_its_password(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, passwords: Passwords
) -> None:
    response = await client.post(USERS, headers=admin.headers, json=new_account())

    assert response.status_code == 201, response.text
    body = response.json()
    assert response.headers["Location"] == f"{USERS}/{body['id']}"
    assert SECRET_FIELDS.isdisjoint(body)
    assert "amber-harbor-lantern" not in response.text
    assert body["email"] == "new.account@example.test"
    assert (body["user_type"], body["status"], body["must_change_password"]) == (
        "internal",
        "active",
        True,
    )
    user = await db_session.get(User, uuid.UUID(body["id"]))
    assert user is not None
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert await passwords.verify(user.password_hash, "amber-harbor-lantern")
    assert user.created_by_id == admin.user_id
    history = select(func.count()).where(PasswordHistory.user_id == user.id)
    assert (await db_session.execute(history)).scalar_one() == 1


async def test_email_addresses_are_unique_in_any_case(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    assert (await client.post(USERS, headers=admin.headers, json=new_account())).status_code == 201
    twin = new_account() | {"email": "NEW.ACCOUNT@example.TEST"}
    response = await client.post(USERS, headers=admin.headers, json=twin)
    assert error_code(response) == (409, "duplicate_record")
    assert field_errors(response) == {("email", "not_unique")}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"password": "short-pass1"}, {("password", "too_short")}),
        ({"password": "x" * 129}, {("password", "too_long")}),
        ({"email": "not-an-email"}, {("email", "invalid_format")}),
        ({"timezone": "Mars/Olympus"}, {("timezone", "invalid_format")}),
        ({"preferred_locale": "fr"}, {("preferred_locale", "invalid_choice")}),
        ({"user_type": "service"}, {("user_type", "unknown_field")}),
        ({"status": "suspended"}, {("status", "unknown_field")}),
        ({"password": "Password123!"}, {("password", "too_common")}),
        ({"password": "my-account-river"}, {("password", "too_common")}),
    ],
    ids=["short", "long", "email", "timezone", "locale", "type", "status", "common", "personal"],
)
async def test_validates_new_accounts_without_echoing_the_password(
    client: httpx.AsyncClient, admin: Caller, changes: dict[str, object], expected: set[object]
) -> None:
    response = await client.post(USERS, headers=admin.headers, json=new_account() | changes)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == expected
    assert "short-pass1" not in response.text
    assert "amber-harbor-lantern" not in response.text


async def test_reads_an_account_without_secrets(
    client: httpx.AsyncClient, admin: Caller, member: Account
) -> None:
    response = await client.get(f"{USERS}/{member.id}", headers=admin.headers)
    assert response.status_code == 200
    body = response.json()
    assert SECRET_FIELDS.isdisjoint(body)
    assert "failed_login_count" not in body
    assert (body["email"], body["status"], body["version"]) == (member.email, "active", 1)


async def test_an_unknown_account_is_not_found(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.get(f"{USERS}/{uuid.uuid7()}", headers=admin.headers)
    assert error_code(response) == (404, "not_found")


async def test_lists_searches_and_filters_accounts(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, users: UserFactory
) -> None:
    await users.create(db_session, email="alpha.person@example.test", display_name="Alpha")
    await users.create(
        db_session, email="beta.person@example.test", display_name="Beta", status="suspended"
    )
    await db_session.commit()

    searched = await client.get(USERS, headers=admin.headers, params={"q": "alpha.person"})
    assert [item["display_name"] for item in searched.json()["items"]] == ["Alpha"]
    suspended = await client.get(USERS, headers=admin.headers, params={"status": "suspended"})
    assert [item["display_name"] for item in suspended.json()["items"]] == ["Beta"]
    assert SECRET_FIELDS.isdisjoint(searched.json()["items"][0])


async def test_updates_an_account(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    body = {"version": 1, "email": "Renamed@Example.test", "display_name": "Synthetic Renamed"}
    response = await client.patch(f"{USERS}/{member.id}", headers=admin.headers, json=body)
    assert response.status_code == 200, response.text
    assert (response.json()["email"], response.json()["version"]) == ("renamed@example.test", 2)
    user = await db_session.get(User, member.id)
    assert user is not None
    assert user.updated_by_id == admin.user_id


async def test_a_new_email_address_must_be_verified_again(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, member: Account
) -> None:
    verified_at = datetime.now(UTC)
    await db_session.execute(
        update(User).where(User.id == member.id).values(email_verified_at=verified_at)
    )
    await db_session.commit()
    url = f"{USERS}/{member.id}"

    # The same address in another case is not a new one.
    same = await client.patch(
        url, headers=admin.headers, json={"version": 1, "email": member.email.upper()}
    )
    assert same.status_code == 200, same.text
    assert same.json()["email_verified_at"] is not None
    moved_to = f"moved.{member.id.hex}@example.test"
    moved = await client.patch(
        url, headers=admin.headers, json={"version": same.json()["version"], "email": moved_to}
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["email_verified_at"] is None


async def test_refuses_stale_duplicate_and_cleared_updates(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, users: UserFactory
) -> None:
    first_email = (await users.create(db_session)).email
    url = f"{USERS}/{(await users.create(db_session)).id}"
    await db_session.commit()

    stale = await client.patch(url, headers=admin.headers, json={"version": 9, "phone": None})
    assert error_code(stale) == (409, "version_conflict")
    duplicate = await client.patch(
        url, headers=admin.headers, json={"version": 1, "email": first_email.upper()}
    )
    assert field_errors(duplicate) == {("email", "not_unique")}
    cleared = await client.patch(url, headers=admin.headers, json={"version": 1, "email": None})
    assert field_errors(cleared) == {("email", "required")}
