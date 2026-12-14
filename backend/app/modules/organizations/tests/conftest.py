"""Fixtures for the `organizations` module: two organizations, callers, and an HTTP client.

Authentication and authorization use the test doubles in `tests/support/access.py`, because the
real `auth` (P1-09) and `access` (P1-12) modules don't exist yet.
"""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db_session
from app.main import build_registry, create_app
from app.modules.organizations.permissions import MODULE_ID, PERMISSIONS
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, install
from tests.support.http import running_client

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
    """The real app with only this module installed, on the test's rolled-back session."""
    app = create_app(
        settings, install(build_registry((MODULE_ID,)), grants), configure_logging=False
    )

    async def use_test_session() -> AsyncIterator[AsyncSession]:
        # Like the real dependency: whatever a request did not commit is rolled back.
        try:
            yield db_session
        finally:
            await db_session.rollback()

    app.dependency_overrides[get_db_session] = use_test_session
    async with running_client(app) as test_client:
        yield test_client


def caller_with(
    grants: GrantTable,
    organization_id: uuid.UUID,
    *permissions: str,
    scope: DataScope = DataScope.ORGANIZATION,
) -> Caller:
    """A new synthetic user holding `permissions` in one organization."""
    caller = Caller(uuid.uuid7(), organization_id)
    grants.grant(caller.user_id, organization_id, *permissions, scope=scope)
    return caller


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
