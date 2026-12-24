"""Fixtures for the `inventory` module: an organization's stockroom, and a client (D-161).

Grants come from the grant table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.tests.support import Staff
from app.modules.inventory.permissions import VIEW
from app.modules.inventory.tests.floor import Floor
from app.modules.inventory.tests.support import ALL_PERMISSIONS, MODULES, Stockroom, switched_on
from tests.support.access import Caller, GrantTable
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
def stockroom(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords, grants: GrantTable
) -> Stockroom:
    return Stockroom(db_session, Staff(db_session, factories, org_a), grants)


@pytest.fixture
def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, org_b: AccessRecords, grants: GrantTable
) -> Stockroom:
    """Another organization's stockroom."""
    return Stockroom(db_session, Staff(db_session, factories, org_b), grants)


@pytest.fixture
async def manager(stockroom: Stockroom) -> Caller:
    """Who may do everything in the module."""
    return stockroom.caller(await stockroom.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def approver(stockroom: Stockroom) -> Caller:
    """Somebody else who may do everything, and so decides on what the manager asks for."""
    return stockroom.caller(await stockroom.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def reader(stockroom: Stockroom) -> Caller:
    """Who sees the catalogue, and changes nothing."""
    return stockroom.caller(await stockroom.person(), VIEW)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
async def floor(client: httpx.AsyncClient, stockroom: Stockroom, manager: Caller) -> Floor:
    warehouse_id = await stockroom.warehouse()
    here, there = await stockroom.location(warehouse_id), await stockroom.location(warehouse_id)
    return Floor(client, stockroom, manager, warehouse_id, here, there)
