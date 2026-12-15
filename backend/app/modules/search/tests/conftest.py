"""Fixtures for global search: an organization with people, documents, and requests (D-094).

The client installs `search` and every module with a source, all switched on. `switches` turns them
off again, for everyone or for one organization.
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.tests.support import Staff
from app.modules.calendar.tests.support import Agenda
from app.modules.documents.tests.support import Library
from app.modules.search.tests.support import MODULES, Switches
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
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
def library(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords, grants: GrantTable
) -> Library:
    """People and documents; `library.caller` gives a person their permissions."""
    return Library(db_session, Staff(db_session, factories, org_a), grants)


@pytest.fixture
def agenda(library: Library, db_session: AsyncSession, grants: GrantTable) -> Agenda:
    """Events of the same people; `agenda.caller` adds to what they may do."""
    return Agenda(db_session, library.staff, grants)


@pytest.fixture
def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, org_b: AccessRecords, grants: GrantTable
) -> Library:
    """Another organization's."""
    return Library(db_session, Staff(db_session, factories, org_b), grants)


@pytest.fixture
def switches() -> Switches:
    return Switches()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, switches: Switches
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switches.install
    ) as test_client:
        yield test_client
