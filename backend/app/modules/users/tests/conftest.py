"""Fixtures for the `users` module: accounts, administrators, and an HTTP client.

Authorization comes from the test doubles in `tests/support/access.py` (D-057). Only `users` is
installed, so accounts belong to no organization and only grants at `all` scope reach them (D-072);
the administrator holds them that way.
"""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.users.permissions import MODULE_ID, PERMISSIONS
from app.modules.users.services.passwords import Passwords, passwords_for
from app.modules.users.tests.factories import Account, UserFactory
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
def organization_id() -> uuid.UUID:
    """The active organization the callers name. Accounts themselves belong to none."""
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
    async with module_client(settings, db_session, grants, MODULE_ID) as test_client:
        yield test_client


@pytest.fixture
async def unlimited_client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    """The client without rate limits, for tests that need more requests than a limit allows."""
    unlimited = settings.model_copy(update={"rate_limits_enabled": False})
    async with module_client(unlimited, db_session, grants, MODULE_ID) as test_client:
        yield test_client


@pytest.fixture
def admin(grants: GrantTable, organization_id: uuid.UUID) -> Caller:
    """Every users permission, group-wide."""
    return caller_with(grants, organization_id, *ALL_PERMISSIONS, scope=DataScope.ALL)


@pytest.fixture
async def member(db_session: AsyncSession, users: UserFactory, passwords: Passwords) -> Account:
    """An active account with the synthetic password."""
    user = await users.with_password(db_session, passwords)
    account = Account(user.id, user.email)
    await db_session.commit()
    return account
