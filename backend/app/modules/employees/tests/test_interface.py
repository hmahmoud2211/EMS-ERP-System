"""The public interface other modules use: placement and reporting lines (ARCHITECTURE §6.2)."""

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import (
    EmployeeName,
    Placement,
    employee_names,
    get_placement,
    manager_chain,
    report_ids,
)
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import MAX_CHAIN_DEPTH
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from app.modules.organizations.interface import Department


async def test_the_placement_of_a_current_employee(
    db_session: AsyncSession, org_a: StaffRecords
) -> None:
    department = await db_session.get(Department, org_a.department_id)
    assert department is not None
    expected = Placement(
        employee_id=org_a.employee_id,
        organization_id=org_a.organization_id,
        branch_id=org_a.branch_id,
        department_id=org_a.department_id,
        department_path=department.path,
        team_id=org_a.team_id,
        job_position_id=org_a.position_id,
        is_department_head=False,
        is_team_lead=False,
    )
    assert await get_placement(db_session, org_a.organization_id, org_a.employee_id) == expected

    await set_status(db_session, org_a.employee_id, "suspended")
    assert await get_placement(db_session, org_a.organization_id, org_a.employee_id) == expected


async def test_no_placement_for_former_employees_or_other_organizations(
    db_session: AsyncSession, org_a: StaffRecords, org_b: StaffRecords
) -> None:
    assert await get_placement(db_session, org_b.organization_id, org_a.employee_id) is None
    await set_status(db_session, org_a.employee_id, "left", left_on=JOINED_ON)
    assert await get_placement(db_session, org_a.organization_id, org_a.employee_id) is None


async def test_names_the_organizations_employees_former_ones_included(
    db_session: AsyncSession, org_a: StaffRecords, org_b: StaffRecords
) -> None:
    await set_status(db_session, org_a.employee_id, "left", left_on=JOINED_ON)
    asked = {org_a.employee_id, org_b.employee_id}
    names = await employee_names(db_session, org_a.organization_id, asked)
    employee = await db_session.get_one(Employee, org_a.employee_id)
    expected = EmployeeName(employee.full_name_en, employee.full_name_ar)
    assert names == {org_a.employee_id: expected}
    assert await employee_names(db_session, org_a.organization_id, set()) == {}


async def test_the_reporting_line_up_and_down(
    db_session: AsyncSession, org_a: StaffRecords, org_b: StaffRecords, chain: Chain
) -> None:
    organization_id = org_a.organization_id
    assert await manager_chain(db_session, organization_id, chain.low) == [chain.mid, chain.top]
    assert await manager_chain(db_session, organization_id, chain.top) == []
    assert await report_ids(db_session, organization_id, chain.top) == [chain.mid, chain.low]
    assert await report_ids(db_session, organization_id, chain.low) == []

    assert await manager_chain(db_session, org_b.organization_id, chain.low) == []
    assert await report_ids(db_session, org_b.organization_id, chain.top) == []


async def test_a_corrupted_loop_still_ends(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords, chain: Chain
) -> None:
    """The services never form a loop; if the data had one, the walk stops at the depth limit."""
    looped = update(Employee).where(Employee.id == chain.top)
    await db_session.execute(looped.values(manager_employee_id=chain.low))
    await db_session.commit()
    walked = await manager_chain(db_session, org_a.organization_id, chain.low)
    assert len(walked) == MAX_CHAIN_DEPTH
    assert walked[:4] == [chain.mid, chain.top, chain.low, chain.mid]
    assert len(await report_ids(db_session, org_a.organization_id, chain.top)) == MAX_CHAIN_DEPTH
