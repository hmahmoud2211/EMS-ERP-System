"""Fixtures for the `approvals` module: an organization with staff, the engine, and a client.

The client installs the platform modules and `approvals`, with the synthetic approvable types
registered and the module switched on. Grants come from the grant table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.permissions import PERMISSIONS
from app.modules.approvals.tests.support import MODULES, HookLog, Review, Staff, extend_with
from app.shared.registries import ModuleRegistry
from tests.support.access import GrantTable
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)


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
def staff(db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords) -> Staff:
    return Staff(db_session, factories, org_a)


@pytest.fixture
def hook_log() -> HookLog:
    return HookLog()


@pytest.fixture
def registry(hook_log: HookLog) -> ModuleRegistry:
    """The engine's registry for tests that call it directly."""
    registry = build_registry(MODULES)
    extend_with(hook_log)(registry)
    return registry


@pytest.fixture
def review(db_session: AsyncSession, registry: ModuleRegistry, org_a: AccessRecords) -> Review:
    return Review(db_session, registry, org_a.organization_id)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, hook_log: HookLog
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=extend_with(hook_log)
    ) as test_client:
        yield test_client
