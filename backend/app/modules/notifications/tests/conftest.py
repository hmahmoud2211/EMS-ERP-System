"""Fixtures for the `notifications` module: two organizations, their members, and a client.

The registry installs the platform modules, `approvals`, and `notifications`, with the synthetic
types of `support.py`. `switches` decides the flags, which start with email on and push off.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.notifications.tests.support import MODULES, Members, Switches, extend_with
from app.shared.registries import ModuleRegistry
from tests.support.access import GrantTable
from tests.support.http import module_client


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
def members(db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords) -> Members:
    return Members(db_session, factories, org_a)


@pytest.fixture
def others(db_session: AsyncSession, factories: AccessFactories, org_b: AccessRecords) -> Members:
    """Members of the other organization."""
    return Members(db_session, factories, org_b)


@pytest.fixture
def switches() -> Switches:
    return Switches()


@pytest.fixture
def registry(switches: Switches) -> ModuleRegistry:
    """For tests that run the worker's side directly."""
    registry = build_registry(MODULES)
    extend_with(switches)(registry)
    return registry


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, switches: Switches
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=extend_with(switches)
    ) as test_client:
        yield test_client
