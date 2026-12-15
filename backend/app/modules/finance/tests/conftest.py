"""Fixtures for the `finance` module: two organizations' books, and a client (D-095).

The client installs the module with those it uses, switched on. Grants come from the grant table
(D-057).
"""

from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.finance.permissions import PERMISSIONS
from app.modules.finance.tests.support import MODULES, Books, Ledger, open_ledger, switched_on
from app.modules.organizations.tests.factories import StructureFactories
from tests.support.access import Caller, GrantTable
from tests.support.http import module_client


@pytest.fixture
def factories() -> StructureFactories:
    return StructureFactories()


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def books(
    db_session: AsyncSession, factories: StructureFactories, grants: GrantTable
) -> Books:
    records = await factories.organization_with_structure(db_session)
    return Books(db_session, records, grants, factories)


@pytest.fixture
async def elsewhere(
    db_session: AsyncSession, factories: StructureFactories, grants: GrantTable
) -> Books:
    """Another organization's books."""
    records = await factories.organization_with_structure(db_session)
    return Books(db_session, records, grants, factories)


@pytest.fixture
async def ledger(books: Books) -> Ledger:
    return await open_ledger(books)


@pytest.fixture
def accountant(books: Books) -> Caller:
    """Every permission of the module, organization-wide."""
    return books.caller(*(definition.code for definition in PERMISSIONS))


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, *MODULES, extend=switched_on
    ) as test_client:
        yield test_client
