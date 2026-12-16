"""Fixtures for the `attendance` module: two organizations' workforces, and a client (D-103).

The client installs the module with those it uses, all switched on. Grants come from the grant
table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.attendance.routers.common import current_time
from app.modules.attendance.tests.support import ALL_PERMISSIONS, MODULES, Workforce, switched_on
from app.modules.attendance.tests.timeclock import Timeclock
from tests.support.access import Caller, GrantTable
from tests.support.http import app_of, module_client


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
async def planner(workforce: Workforce) -> Caller:
    """Every permission of the module, organization-wide."""
    return workforce.caller(await workforce.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
def timeclock(client: httpx.AsyncClient, workforce: Workforce) -> Timeclock:
    """The client, with a time that the test sets."""
    clock = Timeclock(client, workforce)
    app_of(client).dependency_overrides[current_time] = lambda: clock.now
    return clock
