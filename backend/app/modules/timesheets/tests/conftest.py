"""Fixtures for the `timesheets` module: two organizations' people, and a client (D-109).

The client installs the module with those it uses, all switched on. Grants come from the grant table
(D-057).
"""

import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.calendar.tests.support import Agenda
from app.modules.timesheets.routers.common import current_time
from app.modules.timesheets.services import setup
from app.modules.timesheets.tests.support import ALL_PERMISSIONS, MODULES, Office, switched_on
from app.shared.registries import ModuleRegistry, get_registry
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
def registry(client: httpx.AsyncClient) -> ModuleRegistry:
    return get_registry(app_of(client))


@pytest.fixture
def office(client: httpx.AsyncClient, agenda: Agenda, monkeypatch: pytest.MonkeyPatch) -> Office:
    """The module over the API, with a time that the test sets."""
    office = Office(client, agenda)
    app_of(client).dependency_overrides[current_time] = lambda: office.now
    monkeypatch.setattr(setup, "present", lambda: office.now)
    return office


@pytest.fixture
async def hr(agenda: Agenda) -> Caller:
    """Every permission of the module, organization-wide. An employee as well."""
    return agenda.caller(await agenda.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def person(agenda: Agenda) -> Person:
    return await agenda.person()


@pytest.fixture
async def approver(office: Office) -> Person:
    """Who decides everybody's timesheets."""
    approver = await office.person()
    await office.approved_by(approver)
    return approver


@pytest.fixture
async def activity(office: Office) -> uuid.UUID:
    return await office.activity()
