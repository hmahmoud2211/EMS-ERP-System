"""Fixtures for the `auth` module: real sign-in over the whole app.

These tests use the real authenticator and tokens. Permissions come from the grant table, so each
test grants exactly what it needs. Accounts come from the `users` test factories.
"""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.users.tests.conftest import ALL_PERMISSIONS as USER_PERMISSIONS
from app.modules.users.tests.factories import Account, Passwords, UserFactory, passwords_for
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.http import signed_in_client


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
def organization_id() -> uuid.UUID:
    return uuid.uuid7()


@pytest.fixture
def passwords(settings: Settings) -> Passwords:
    return passwords_for(settings)


@pytest.fixture
def users() -> UserFactory:
    return UserFactory()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with signed_in_client(settings, db_session, grants) as test_client:
        yield test_client


@pytest.fixture
async def unlimited_client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    """Without rate limits, for tests that sign in more often than the limits allow."""
    unlimited = settings.model_copy(update={"rate_limits_enabled": False})
    async with signed_in_client(unlimited, db_session, grants) as test_client:
        yield test_client


async def _account(session: AsyncSession, users: UserFactory, passwords: Passwords) -> Account:
    user = await users.with_password(session, passwords)
    account = Account(user.id, user.email)
    await session.commit()
    return account


@pytest.fixture
async def member(db_session: AsyncSession, users: UserFactory, passwords: Passwords) -> Account:
    return await _account(db_session, users, passwords)


@pytest.fixture
async def admin(
    db_session: AsyncSession,
    users: UserFactory,
    passwords: Passwords,
    grants: GrantTable,
    organization_id: uuid.UUID,
) -> Account:
    """An account holding every users permission, group-wide."""
    account = await _account(db_session, users, passwords)
    grants.grant(account.id, organization_id, *USER_PERMISSIONS, scope=DataScope.ALL)
    return account
