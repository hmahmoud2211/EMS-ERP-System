"""Fixtures for the `audit` module: two organizations with a trail, and a client.

The client installs `users`, `organizations`, `employees`, and `access` besides `audit`, so the
memberships that decide who sees which account events are real. Grants come from the grant table
(D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.audit.permissions import MODULE_ID, PERMISSIONS
from app.modules.audit.tests.factories import AuditRecords, organization_with_trail
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
MODULES = ("users", "organizations", "employees", "access", MODULE_ID)


@pytest.fixture
def factories() -> AccessFactories:
    return AccessFactories()


@pytest.fixture
async def org_a(db_session: AsyncSession, factories: AccessFactories) -> AuditRecords:
    return await organization_with_trail(db_session, factories)


@pytest.fixture
async def org_b(db_session: AsyncSession, factories: AccessFactories) -> AuditRecords:
    return await organization_with_trail(db_session, factories)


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
def admin(grants: GrantTable, org_a: AuditRecords) -> Caller:
    """Every audit permission in organization A, organization-wide."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def group_auditor(grants: GrantTable, org_a: AuditRecords) -> Caller:
    """Every audit permission, group-wide, acting from organization A."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=DataScope.ALL)
