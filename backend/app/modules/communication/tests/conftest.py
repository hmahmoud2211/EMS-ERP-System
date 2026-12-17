"""Fixtures for the `communication` module: two organizations' people, and a client (D-111).

The client installs the module with those it uses, all switched on. Grants come from the grant table
(D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.calendar.tests.support import Agenda
from app.modules.communication.routers.common import current_time
from app.modules.communication.tests.support import (
    ALL_PERMISSIONS,
    MODULES,
    Board,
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
def board(client: httpx.AsyncClient, agenda: Agenda) -> Board:
    """The module over the API, with a time that the test sets."""
    app = app_of(client)
    board = Board(client, agenda, get_registry(app))
    app.dependency_overrides[current_time] = lambda: board.now
    return board


@pytest.fixture
async def publisher(agenda: Agenda) -> Caller:
    """Every permission of the module, organization-wide. An employee as well."""
    return agenda.caller(await agenda.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def reader(board: Board) -> Caller:
    """An employee with no more than every employee has."""
    return await board.reader()
