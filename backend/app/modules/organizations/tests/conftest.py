"""Fixtures for the `organizations` module: two organizations, callers, and an HTTP client.

Authentication and authorization use the test doubles in `tests/support/access.py`, because the
real `auth` (P1-09) and `access` (P1-12) modules don't exist yet. Other modules' tests reuse the
structure factories and `ALL_PERMISSIONS`.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.organizations.permissions import MODULE_ID, PERMISSIONS
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)


@pytest.fixture
def factories() -> StructureFactories:
    return StructureFactories()


@pytest.fixture
async def org_a(db_session: AsyncSession, factories: StructureFactories) -> OrgRecords:
    return await factories.organization_with_structure(db_session)


@pytest.fixture
async def org_b(db_session: AsyncSession, factories: StructureFactories) -> OrgRecords:
    return await factories.organization_with_structure(db_session)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(settings, db_session, grants, MODULE_ID) as test_client:
        yield test_client


@pytest.fixture
def admin(grants: GrantTable, org_a: OrgRecords) -> Caller:
    """Every module permission in organization A, organization-wide."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def admin_b(grants: GrantTable, org_b: OrgRecords) -> Caller:
    """Every module permission in organization B, organization-wide."""
    return caller_with(grants, org_b.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def group_admin(grants: GrantTable, org_a: OrgRecords) -> Caller:
    """Every module permission with the group-wide `all` scope, acting from organization A."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=DataScope.ALL)
