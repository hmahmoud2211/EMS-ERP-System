"""Structure records in use by current employees can't be deactivated (ARCHITECTURE §6.3).

`organizations` asks the usage checks that `employees` registers, without importing it. Active and
suspended employees count as current; former employees don't.
"""

import uuid
from dataclasses import dataclass

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import build_registry
from app.modules.employees.models import Employee
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from app.modules.organizations.interface import usage
from tests.support.access import Caller
from tests.support.api import error_code


@dataclass(frozen=True)
class Targets:
    """A record of each kind whose only dependents are employees."""

    organization: uuid.UUID
    branch: uuid.UUID
    department: uuid.UUID
    team: uuid.UUID
    position: uuid.UUID


URLS = {
    "organization": "/api/v1/organizations",
    "branch": "/api/v1/branches",
    "department": "/api/v1/departments",
    "team": "/api/v1/teams",
    "position": "/api/v1/job-positions",
}


@pytest.fixture
async def targets(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords
) -> Targets:
    """Org A's team and position hold its employee. A second employee sits in a new branch and a
    new organization-wide department, which no structure record depends on."""
    organization_id = org_a.organization_id
    branch = await factories.branches.create(db_session, organization_id=organization_id)
    department = await factories.departments.create(db_session, organization_id=organization_id)
    await factories.employees.create(
        db_session,
        organization_id=organization_id,
        branch_id=branch.id,
        department_id=department.id,
    )
    records = Targets(organization_id, branch.id, department.id, org_a.team_id, org_a.position_id)
    await db_session.commit()
    return records


async def _set_everyone(session: AsyncSession, organization_id: uuid.UUID, status: str) -> None:
    left_on = JOINED_ON if status == "left" else None
    everyone = update(Employee).where(Employee.organization_id == organization_id)
    await session.execute(everyone.values(status=status, left_on=left_on))
    await session.commit()


async def _deactivate(
    client: httpx.AsyncClient, caller: Caller, targets: Targets, resource: str
) -> httpx.Response:
    url = f"{URLS[resource]}/{getattr(targets, resource)}/actions/deactivate"
    return await client.post(url, headers=caller.headers, json={"version": 1})


@pytest.mark.parametrize("resource", URLS)
@pytest.mark.parametrize("status", ["active", "suspended"])
async def test_records_of_current_employees_stay_active(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    structure_admin: Caller,
    targets: Targets,
    resource: str,
    status: str,
) -> None:
    await _set_everyone(db_session, targets.organization, status)
    response = await _deactivate(client, structure_admin, targets, resource)
    assert error_code(response) == (409, "organizations.active_dependents")


@pytest.mark.parametrize("resource", URLS)
async def test_records_of_former_employees_can_be_deactivated(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    structure_admin: Caller,
    targets: Targets,
    resource: str,
) -> None:
    await _set_everyone(db_session, targets.organization, "left")
    response = await _deactivate(client, structure_admin, targets, resource)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "inactive"


def test_employees_registers_a_check_for_every_structure_record() -> None:
    registry = build_registry(("organizations", "employees"))
    targets = {usage.ORGANIZATION, usage.BRANCH, usage.DEPARTMENT, usage.TEAM, usage.JOB_POSITION}
    assert set(registry.usage_checks) == targets
    assert all(len(checks) == 1 for checks in registry.usage_checks.values())


def test_without_employees_nothing_is_in_use() -> None:
    assert build_registry(("organizations",)).usage_checks == {}
