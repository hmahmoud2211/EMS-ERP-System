"""Fixtures for the `leave` module: two organizations' workforces, and a client (D-107).

The client installs the module with those it uses, all switched on. Grants come from the grant
table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.attendance.tests.support import Workforce
from app.modules.leave.routers.common import current_time
from app.modules.leave.services import setup
from app.modules.leave.tests.desk import ALL_PERMISSIONS, MODULES, Desk, switched_on
from app.shared.registries import ModuleRegistry, get_registry
from app.shared.services.jobs import JobContext
from tests.support.access import Caller, GrantTable
from tests.support.http import app_of, module_client
from tests.support.jobs import job_sessions


@pytest.fixture
def factories() -> AccessFactories:
    return AccessFactories()


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def workforce(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> Workforce:
    records = await factories.organization_with_access(db_session)
    return Workforce(db_session, Staff(db_session, factories, records), grants)


@pytest.fixture
async def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> Workforce:
    """Another organization's workforce."""
    records = await factories.organization_with_access(db_session)
    return Workforce(db_session, Staff(db_session, factories, records), grants)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
def registry(client: httpx.AsyncClient) -> ModuleRegistry:
    return get_registry(app_of(client))


@pytest.fixture
def desk(
    client: httpx.AsyncClient,
    workforce: Workforce,
    registry: ModuleRegistry,
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> Desk:
    """The module over the API, with a time that the test sets."""
    context = JobContext(job_sessions(workforce.session), registry, settings)
    desk = Desk(client, workforce, context)
    app_of(client).dependency_overrides[current_time] = lambda: desk.now
    monkeypatch.setattr(setup, "present", lambda: desk.now)
    return desk


@pytest.fixture
async def hr(workforce: Workforce) -> Caller:
    """Every permission of the module, organization-wide. An employee as well."""
    return workforce.caller(await workforce.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def person(desk: Desk) -> Person:
    return await desk.person()


@pytest.fixture
async def approver(desk: Desk) -> Person:
    """Who decides everybody's leave."""
    approver = await desk.workforce.person()
    await desk.approved_by(approver)
    return approver
