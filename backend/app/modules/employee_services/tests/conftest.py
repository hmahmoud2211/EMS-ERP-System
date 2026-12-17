"""Fixtures for the `employee_services` module: two organizations' people, and a client (D-111).

The client installs the module with those it uses, all switched on. Grants come from the grant table
(D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.calendar.tests.support import Agenda
from app.modules.employee_services.routers.common import current_time
from app.modules.employee_services.tests.support import (
    ALL_PERMISSIONS,
    MODULES,
    Counter,
    switched_on,
)
from app.shared.registries import get_registry
from tests.support.access import Caller, GrantTable
from tests.support.http import app_of, module_client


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
    """Another organization's people."""
    records = await factories.organization_with_access(db_session)
    return Agenda(db_session, Staff(db_session, factories, records), grants)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
def counter(client: httpx.AsyncClient, agenda: Agenda) -> Counter:
    """The module over the API, with a time that the test sets."""
    app = app_of(client)
    counter = Counter(client, agenda, get_registry(app))
    app.dependency_overrides[current_time] = lambda: counter.now
    return counter


@pytest.fixture
async def hr(agenda: Agenda) -> Caller:
    """Every permission of the module, organization-wide. An employee as well."""
    return agenda.caller(await agenda.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def person(agenda: Agenda) -> Person:
    return await agenda.person()


@pytest.fixture
async def worker(counter: Counter) -> Caller:
    """Somebody who does what everybody's department is asked for."""
    return await counter.worker()
