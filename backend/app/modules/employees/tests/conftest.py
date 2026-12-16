"""Fixtures for the `employees` module: two staffed organizations, callers, and an HTTP client.

The structure comes from the `organizations` test factories, and authorization from the test doubles
in `tests/support/access.py` (D-057).
"""

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.employees.permissions import MODULE_ID, PERMISSIONS
from app.modules.employees.tests.factories import StaffRecords
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords
from app.modules.organizations.tests.conftest import ALL_PERMISSIONS as STRUCTURE_PERMISSIONS
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.http import module_client

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)


@pytest.fixture
def factories() -> ProfileFactories:
    return ProfileFactories()


@pytest.fixture
async def org_a(db_session: AsyncSession, factories: ProfileFactories) -> StaffRecords:
    return await factories.organization_with_staff(db_session)


@pytest.fixture
async def org_b(db_session: AsyncSession, factories: ProfileFactories) -> StaffRecords:
    return await factories.organization_with_staff(db_session)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    async with module_client(
        settings, db_session, grants, "organizations", MODULE_ID
    ) as test_client:
        yield test_client


@pytest.fixture
def admin(grants: GrantTable, org_a: StaffRecords) -> Caller:
    """Every employees permission in organization A, organization-wide."""
    return caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def admin_b(grants: GrantTable, org_b: StaffRecords) -> Caller:
    """Every employees permission in organization B, organization-wide."""
    return caller_with(grants, org_b.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def structure_admin(grants: GrantTable, org_a: StaffRecords) -> Caller:
    """Every organizations permission, group-wide, acting from organization A."""
    return caller_with(grants, org_a.organization_id, *STRUCTURE_PERMISSIONS, scope=DataScope.ALL)


@dataclass(frozen=True)
class Chain:
    """A reporting line in organization A: `low` reports to `mid`, who reports to `top`."""

    top: uuid.UUID
    mid: uuid.UUID
    low: uuid.UUID


@pytest.fixture
async def chain(
    db_session: AsyncSession, factories: ProfileFactories, org_a: StaffRecords
) -> Chain:
    """`top` is org A's employee. Names sort `low` before `mid` before `top`."""
    employees = factories.employees
    mid = await employees.placed_in(
        db_session, org_a, manager_employee_id=org_a.employee_id, full_name_en="Synthetic B Mid"
    )
    low = await employees.placed_in(
        db_session, org_a, manager_employee_id=mid.id, full_name_en="Synthetic A Low"
    )
    records = Chain(org_a.employee_id, mid.id, low.id)
    await db_session.commit()
    return records


@pytest.fixture
async def profile_a(db_session: AsyncSession, factories: ProfileFactories) -> ProfileRecords:
    return await factories.organization_with_profiles(db_session)


@pytest.fixture
async def profile_b(db_session: AsyncSession, factories: ProfileFactories) -> ProfileRecords:
    return await factories.organization_with_profiles(db_session)


@pytest.fixture
def hr(grants: GrantTable, profile_a: ProfileRecords) -> Caller:
    """Every employees permission in profile A's organization, organization-wide."""
    return caller_with(grants, profile_a.organization_id, *ALL_PERMISSIONS)


@pytest.fixture
def hr_b(grants: GrantTable, profile_b: ProfileRecords) -> Caller:
    """Every employees permission in profile B's organization, organization-wide."""
    return caller_with(grants, profile_b.organization_id, *ALL_PERMISSIONS)
