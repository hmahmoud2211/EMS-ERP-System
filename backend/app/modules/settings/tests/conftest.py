"""Fixtures for the `settings` module: two organizations with staff and access, and a client.

The client installs `users`, `organizations`, `employees`, and `access` besides `settings`, so a
module can be switched off and memberships are real, and registers two synthetic numbered document
types. Grants come from the grant table (D-057). Cached configurations are cleared after each test:
a test's database changes roll back, Redis doesn't.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.redis import create_redis
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.settings.permissions import MODULE_ID, PERMISSIONS
from app.modules.settings.tests.numbering import add_test_types
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
MODULES = ("users", "organizations", "employees", "access", MODULE_ID)


@pytest.fixture(autouse=True)
async def _forget_cached_configurations(settings: Settings) -> AsyncIterator[None]:
    yield
    redis = create_redis(settings)
    try:
        pattern = f"{settings.rate_limit_namespace}:settings:configuration:*"
        async for key in redis.scan_iter(match=pattern, count=500):
            await redis.delete(key)
    finally:
        await redis.aclose()


@pytest.fixture
def factories() -> AccessFactories:
    return AccessFactories()


@pytest.fixture
async def org_a(db_session: AsyncSession, factories: AccessFactories) -> AccessRecords:
    return await factories.organization_with_access(db_session)


@pytest.fixture
async def org_b(db_session: AsyncSession, factories: AccessFactories) -> AccessRecords:
    return await factories.organization_with_access(db_session)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=add_test_types
    ) as test_client:
        yield test_client


@pytest.fixture
def admin(grants: GrantTable, org_a: AccessRecords) -> Caller:
    """Every settings permission in organization A, organization-wide."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS)
