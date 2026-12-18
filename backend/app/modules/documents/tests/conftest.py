"""Fixtures for the `documents` module: an organization with a library, and a client (D-092).

The client installs the module with those it uses, all switched on, and a synthetic kind of record
that documents are linked to (`shelves.py`). Grants come from the grant table (D-057);
`test_visibility.py` also covers narrow scopes with it.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.tests.support import Staff
from app.modules.documents.tests.shelves import Shelves
from app.modules.documents.tests.support import MODULES, Library
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from tests.support.access import GrantTable
from tests.support.http import module_client
from tests.support.jobs import job_sessions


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
def library(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords, grants: GrantTable
) -> Library:
    return Library(db_session, Staff(db_session, factories, org_a), grants)


@pytest.fixture
def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, org_b: AccessRecords, grants: GrantTable
) -> Library:
    """Another organization's library."""
    return Library(db_session, Staff(db_session, factories, org_b), grants)


@pytest.fixture
def shelves() -> Shelves:
    return Shelves()


@pytest.fixture
def registry(shelves: Shelves) -> ModuleRegistry:
    """For jobs and dispatch, which run outside a request."""
    registry = build_registry(MODULES)
    shelves.register(registry)
    return registry


@pytest.fixture
def jobs(db_session: AsyncSession, registry: ModuleRegistry, settings: Settings) -> JobContext:
    return JobContext(job_sessions(db_session), registry, settings)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, shelves: Shelves
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=shelves.register
    ) as test_client:
        yield test_client
