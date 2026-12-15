"""Fixtures for the `access` module: two organizations with roles, callers, and two clients.

- `client` uses the grant table (D-057), for the endpoint matrix and the role and assignment APIs.
- `resolving_client` uses the real resolver: grants come from the assignments in the database.

Both install `users`, `organizations`, `employees`, and `access`, so memberships and placements
are real.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.enums import SUPER_ADMIN
from app.modules.access.permissions import MODULE_ID, PERMISSIONS
from app.modules.access.tests.factories import (
    AccessFactories,
    AccessRecords,
    assign,
    template_id,
)
from app.modules.access.tests.layout import Layout, build_layout
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with, ensure_test_user
from tests.support.http import access_client, module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
MODULES = ("users", "organizations", "employees", MODULE_ID)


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
async def layout(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords
) -> Layout:
    return await build_layout(db_session, factories, org_a)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(settings, db_session, grants, *MODULES) as test_client:
        yield test_client


@pytest.fixture
async def resolving_client(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[httpx.AsyncClient]:
    """Grants come from the role assignments and templates in the database."""
    async with access_client(settings, db_session) as test_client:
        yield test_client


@pytest.fixture
def admin(grants: GrantTable, org_a: AccessRecords) -> Caller:
    """Every access permission in organization A, organization-wide."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def group_admin(grants: GrantTable, org_a: AccessRecords) -> Caller:
    """Every access permission, group-wide, acting from organization A."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=DataScope.ALL)


async def make_super_admin(session: AsyncSession, caller: Caller) -> None:
    """Gives the caller's account the system role, which SoD-06 checks look for."""
    await ensure_test_user(session, caller.user_id)
    role_id = await template_id(session, SUPER_ADMIN)
    await assign(session, caller.user_id, role_id, caller.organization_id)
    await session.commit()
