"""Where an employee sits: the branch, department, team, and position must fit together (D-036)."""

import uuid
from dataclasses import dataclass

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.tests.api import edit
from app.modules.employees.tests.endpoints import EMPLOYEES, new_hire
from app.modules.employees.tests.factories import StaffFactories, StaffRecords
from app.modules.organizations.interface import Department, JobPosition, Team
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

MISMATCH = (422, "employees.placement_mismatch")


@dataclass(frozen=True)
class Elsewhere:
    """Structure outside org A's default placement: a second branch, an organization-wide
    department, and a position open to every department."""

    branch_id: uuid.UUID
    department_id: uuid.UUID
    position_id: uuid.UUID


@pytest.fixture
async def elsewhere(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords
) -> Elsewhere:
    organization_id = org_a.organization_id
    branch = await factories.branches.create(db_session, organization_id=organization_id)
    department = await factories.departments.create(db_session, organization_id=organization_id)
    position = await factories.positions.create(db_session, organization_id=organization_id)
    records = Elsewhere(branch.id, department.id, position.id)
    await db_session.commit()
    return records


async def test_a_branch_limited_department_fixes_the_branch(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, elsewhere: Elsewhere
) -> None:
    """Org A's department is limited to its first branch."""
    body = new_hire(org_a) | {"branch_id": str(elsewhere.branch_id)}
    response = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert error_code(response) == MISMATCH
    assert field_errors(response) == {("branch_id", "invalid_choice")}


async def test_the_team_and_position_must_belong_to_the_department(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, elsewhere: Elsewhere
) -> None:
    body = new_hire(org_a) | {"department_id": str(elsewhere.department_id)}
    response = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert error_code(response) == MISMATCH
    assert field_errors(response) == {
        ("team_id", "invalid_choice"),
        ("job_position_id", "invalid_choice"),
    }

    fitting = body | {"team_id": None, "job_position_id": str(elsewhere.position_id)}
    created = await client.post(EMPLOYEES, headers=admin.headers, json=fitting)
    assert created.status_code == 201, created.text
    assert created.json()["branch"]["id"] == str(org_a.branch_id)


async def test_an_organization_wide_position_fits_any_department(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, elsewhere: Elsewhere
) -> None:
    body = new_hire(org_a) | {"job_position_id": str(elsewhere.position_id)}
    assert (await client.post(EMPLOYEES, headers=admin.headers, json=body)).status_code == 201


async def test_a_new_placement_needs_active_records(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: StaffRecords
) -> None:
    for model, record_id in ((Team, org_a.team_id), (JobPosition, org_a.position_id)):
        await db_session.execute(
            update(model).where(model.id == record_id).values(status="inactive")
        )
    await db_session.commit()
    response = await client.post(EMPLOYEES, headers=admin.headers, json=new_hire(org_a))
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {
        ("team_id", "inactive_reference"),
        ("job_position_id", "inactive_reference"),
    }


async def test_moving_department_needs_a_team_and_position_that_fit(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, elsewhere: Elsewhere
) -> None:
    """The team and position don't follow the department: HR sends them with it."""
    alone = await edit(client, admin, org_a.employee_id, department_id=elsewhere.department_id)
    assert error_code(alone) == MISMATCH
    assert field_errors(alone) == {
        ("team_id", "invalid_choice"),
        ("job_position_id", "invalid_choice"),
    }

    moved = await edit(
        client,
        admin,
        org_a.employee_id,
        department_id=elsewhere.department_id,
        team_id=None,
        job_position_id=elsewhere.position_id,
    )
    assert moved.status_code == 200, moved.text
    assert (moved.json()["team"], moved.json()["department"]["id"]) == (
        None,
        str(elsewhere.department_id),
    )


async def test_a_later_structure_change_is_checked_at_the_next_placement_change(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    org_a: StaffRecords,
    elsewhere: Elsewhere,
) -> None:
    """Limiting the department to another branch doesn't move anyone, or block other edits."""
    limited = update(Department).where(Department.id == org_a.department_id)
    await db_session.execute(limited.values(branch_id=elsewhere.branch_id))
    await db_session.commit()

    renamed = await edit(client, admin, org_a.employee_id, full_name_en="Synthetic Renamed")
    assert renamed.status_code == 200
    assert renamed.json()["branch"]["id"] == str(org_a.branch_id)

    new_position = await edit(
        client, admin, org_a.employee_id, job_position_id=elsewhere.position_id
    )
    assert field_errors(new_position) == {("branch_id", "invalid_choice")}
    rebranched = await edit(
        client,
        admin,
        org_a.employee_id,
        branch_id=elsewhere.branch_id,
        job_position_id=elsewhere.position_id,
    )
    assert rebranched.status_code == 200, rebranched.text
