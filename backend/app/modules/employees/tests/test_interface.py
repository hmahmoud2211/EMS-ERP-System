"""The public interface other modules use: placement, reporting lines, and whom a scope reaches
(ARCHITECTURE §6.2)."""

import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import (
    EmployeeName,
    Placement,
    accounts_in,
    employed_from,
    employee_names,
    employees_in,
    get_placement,
    manager_chain,
    of_employees_in,
    report_ids,
)
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import MAX_CHAIN_DEPTH
from app.modules.employees.tests.api import linked, set_status
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from app.modules.organizations.interface import Department
from app.shared.services.scope import DataScope, OrgScope, Reach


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


async def test_the_employees_a_scope_reaches(
    db_session: AsyncSession, org_a: StaffRecords, org_b: StaffRecords, chain: Chain
) -> None:
    """Former ones too, with their last day. Their records are those of whoever is reached."""
    await set_status(db_session, chain.low, "left", left_on=JOINED_ON)
    asked = {org_a.employee_id, chain.low, org_b.employee_id}
    organization_id = org_a.organization_id
    reach = Reach(employee_ids=frozenset({chain.low, org_b.employee_id}))

    async def reached(scope: OrgScope) -> set[uuid.UUID]:
        found = await employees_in(db_session, scope, asked)
        # A query about their records agrees: here the records are the employees themselves.
        condition = of_employees_in(scope, Employee.id)
        records = select(Employee.id).where(
            Employee.organization_id == organization_id, Employee.id.in_(asked), condition
        )
        assert set((await db_session.execute(records)).scalars()) == set(found)
        return set(found)

    whole = OrgScope(organization_id, DataScope.ORGANIZATION)
    assert await reached(whole) == {org_a.employee_id, chain.low}
    assert await reached(OrgScope(organization_id, DataScope.TEAM, reach)) == {chain.low}
    assert await reached(OrgScope(organization_id, DataScope.TEAM)) == set()
    assert await employees_in(db_session, whole, []) == {}

    employments = await employees_in(db_session, whole, asked)
    former, current = employments[chain.low], employments[org_a.employee_id]
    assert (former.joined_on, former.left_on) == (JOINED_ON, JOINED_ON)
    assert (current.branch_id, current.left_on) == (org_a.branch_id, None)
    assert current.summary.id == org_a.employee_id


async def test_who_has_not_left_by_a_day(
    db_session: AsyncSession, org_a: StaffRecords, org_b: StaffRecords
) -> None:
    """Their last day is still one of theirs."""

    async def employed(organization_id: uuid.UUID, days_later: int) -> bool:
        day = JOINED_ON + timedelta(days=days_later)
        condition = employed_from(organization_id, Employee.id, day)
        statement = select(Employee.id).where(Employee.id == org_a.employee_id, condition)
        return (await db_session.execute(statement)).scalar_one_or_none() is not None

    assert await employed(org_a.organization_id, 1000)
    assert not await employed(org_b.organization_id, 0)
    await set_status(db_session, org_a.employee_id, "left", left_on=JOINED_ON)
    assert await employed(org_a.organization_id, 0)
    assert not await employed(org_a.organization_id, 1)


async def test_the_accounts_of_those_who_work_in_a_department(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords, org_b: StaffRecords
) -> None:
    """Or in one under it: current employees who can sign in (D-111)."""
    top = await db_session.get_one(Department, org_a.department_id)
    under = await factories.departments.create(db_session, parent=top)
    beside = await factories.departments.create(
        db_session, organization_id=org_a.organization_id, branch_id=org_a.branch_id
    )
    paths = (top.path, under.path)

    async def account(records: StaffRecords = org_a, **employee: object) -> uuid.UUID:
        created = await factories.employees.placed_in(db_session, records, **employee)
        return (await linked(db_session, created.id, records.organization_id)).user_id

    in_top, in_under = await account(), await account(department_id=under.id)
    in_beside, _ = await account(department_id=beside.id), await account(org_b)
    await account(status="left", left_on=JOINED_ON)
    found = [await accounts_in(db_session, org_a.organization_id, each) for each in (*paths, None)]
    assert found == [{in_top, in_under}, {in_under}, {in_top, in_under, in_beside}]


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
