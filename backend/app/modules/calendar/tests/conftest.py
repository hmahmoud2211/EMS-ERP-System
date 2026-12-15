"""Fixtures for the `calendar` module: an organization's agenda, and a client (D-093).

The client installs the module with those it uses, all switched on. Grants come from the grant
table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.calendar.tests.support import MODULES, Agenda, switched_on
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from tests.support.access import GrantTable
from tests.support.http import module_client
from tests.support.jobs import job_sessions


@pytest.fixture
def factories() -> AccessFactories:
    return AccessFactories()


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def agenda(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> Agenda:
    records = await factories.organization_with_access(db_session)
    return Agenda(db_session, Staff(db_session, factories, records), grants)


@pytest.fixture
async def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> Agenda:
    """Another organization's agenda."""
    records = await factories.organization_with_access(db_session)
    return Agenda(db_session, Staff(db_session, factories, records), grants)


@pytest.fixture
def registry() -> ModuleRegistry:
    """For jobs and dispatch, which run outside a request."""
    registry = build_registry(MODULES)
    switched_on(registry)
    return registry


@pytest.fixture
def jobs(db_session: AsyncSession, registry: ModuleRegistry, settings: Settings) -> JobContext:
    return JobContext(job_sessions(db_session), registry, settings)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client
