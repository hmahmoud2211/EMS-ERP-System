"""Fixtures for the `procurement` module: an organization's purchasing office, and a client (D-166).

Grants come from the grant table (D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.procurement.permissions import VIEW
from app.modules.procurement.tests.support import (
    ALL_PERMISSIONS,
    MODULES,
    Api,
    PurchasingOffice,
    switched_on,
)
from app.modules.procurement.tests.yard import Yard, waiting_yard
from tests.support.access import Caller, GrantTable
from tests.support.http import module_client


@pytest.fixture
def factories() -> AccessFactories:
    return AccessFactories()


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def office(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> PurchasingOffice:
    organization = await factories.organization_with_access(db_session)
    return PurchasingOffice(db_session, Staff(db_session, factories, organization), grants)


@pytest.fixture
async def elsewhere(
    db_session: AsyncSession, factories: AccessFactories, grants: GrantTable
) -> PurchasingOffice:
    """Another organization's."""
    organization = await factories.organization_with_access(db_session)
    return PurchasingOffice(db_session, Staff(db_session, factories, organization), grants)


@pytest.fixture
async def manager(office: PurchasingOffice) -> Caller:
    """Who may do everything in the module."""
    return office.caller(await office.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def second(office: PurchasingOffice) -> Caller:
    """Somebody else who may do everything, and so decides on what the manager asks for."""
    return office.caller(await office.person(), *ALL_PERMISSIONS)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client


@pytest.fixture
def api(client: httpx.AsyncClient, manager: Caller) -> Api:
    return Api(client, manager)


@pytest.fixture
def other(client: httpx.AsyncClient, second: Caller) -> Api:
    return Api(client, second)


@pytest.fixture
async def reader(client: httpx.AsyncClient, office: PurchasingOffice) -> Api:
    """Who sees suppliers, and changes nothing."""
    return Api(client, office.caller(await office.person(), VIEW))


@pytest.fixture
def manager_id(manager: Caller) -> str:
    return str(manager.user_id)


@pytest.fixture
async def yard(api: Api, office: PurchasingOffice) -> Yard:
    return await waiting_yard(api, office)
