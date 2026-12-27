"""Fixtures for the `projects` module: the organization's projects, and two clients (D-135).

- `client` takes grants from the grant table (D-057).
- `resolving_client` uses the real resolver, for what the `project` scope reaches.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.tests.support import Staff
from app.modules.contracts.tests.support import Contracting
from app.modules.crm.tests.support import SalesOffice
from app.modules.projects.tests.support import ALL_PERMISSIONS, MODULES, Delivery, switched_on
from app.modules.sales.tests.support import Quoting
from app.modules.tenders.tests.support import Tendering
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller, GrantTable
from tests.support.http import access_client, module_client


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


def _delivery(
    session: AsyncSession, factories: AccessFactories, org: AccessRecords, grants: GrantTable
) -> Delivery:
    office = SalesOffice(session, Staff(session, factories, org), grants)
    return Delivery(Contracting(Tendering(Quoting(office))))


@pytest.fixture
def delivery(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords, grants: GrantTable
) -> Delivery:
    return _delivery(db_session, factories, org_a, grants)


@pytest.fixture
def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, org_b: AccessRecords, grants: GrantTable
) -> Delivery:
    """Another organization's projects."""
    return _delivery(db_session, factories, org_b, grants)


@pytest.fixture
async def manager(delivery: Delivery) -> Caller:
    """Who may do everything with projects, and sees contracts and the CRM."""
    person = await delivery.person()
    return delivery.caller(person, *ALL_PERMISSIONS, "contracts.view", "crm.view")


@pytest.fixture
def registry() -> ModuleRegistry:
    """For dispatch, which runs outside a request."""
    return build_registry(MODULES)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
async def resolving_client(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[httpx.AsyncClient]:
    async with access_client(settings, db_session, extend=switched_on) as test_client:
        yield test_client
