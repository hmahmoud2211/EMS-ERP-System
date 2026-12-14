"""Database guarantees that hold even if a service check is missed (DATABASE_SCHEMA §3)."""

import uuid
from collections.abc import Callable
from datetime import date
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee
from app.modules.employees.services.base import CONSTRAINTS
from app.modules.employees.tests.factories import EmployeeFactory, StaffFactories, StaffRecords
from tests.support.constraints import insert, schema_names, violated_constraint

type Build = Callable[[EmployeeFactory, StaffRecords, StaffRecords], Employee]


def _in(records: StaffRecords) -> dict[str, Any]:
    return {
        "organization_id": records.organization_id,
        "branch_id": records.branch_id,
        "department_id": records.department_id,
    }


CROSS_ORGANIZATION_LINKS: dict[str, Build] = {
    "fk_employees_organization_id_branch_id_branches": lambda f, a, b: f.build(
        **_in(a) | {"branch_id": b.branch_id}
    ),
    "fk_employees_organization_id_department_id_departments": lambda f, a, b: f.build(
        **_in(a) | {"department_id": b.department_id}
    ),
    "fk_employees_organization_id_team_id_teams": lambda f, a, b: f.build(
        **_in(a), team_id=b.team_id
    ),
    "fk_employees_organization_id_job_position_id_job_positions": lambda f, a, b: f.build(
        **_in(a), job_position_id=b.position_id
    ),
    "fk_employees_organization_id_manager_employee_id_employees": lambda f, a, b: f.build(
        **_in(a), manager_employee_id=b.employee_id
    ),
}


@pytest.mark.parametrize("constraint", CROSS_ORGANIZATION_LINKS)
async def test_composite_keys_reject_links_into_another_organization(
    db_session: AsyncSession,
    factories: StaffFactories,
    org_a: StaffRecords,
    org_b: StaffRecords,
    constraint: str,
) -> None:
    record = CROSS_ORGANIZATION_LINKS[constraint](factories.employees, org_a, org_b)
    assert await violated_constraint(db_session, record) == constraint


CHECKS: dict[str, dict[str, Any]] = {
    "ck_employees_team_lead_has_team": {"is_team_lead": True},
    "ck_employees_left_on_matches_status": {"status": "left"},
    "ck_employees_left_after_joined": {"status": "left", "left_on": date(2025, 12, 31)},
    "ck_employees_status": {"status": "retired"},
    "ck_employees_name_present": {"full_name_en": None, "full_name_ar": None},
}


@pytest.mark.parametrize("constraint", CHECKS)
async def test_check_constraints_back_the_service_rules(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords, constraint: str
) -> None:
    record = factories.employees.build(**_in(org_a), **CHECKS[constraint])
    assert await violated_constraint(db_session, record) == constraint


async def test_a_record_is_not_its_own_manager_and_leavers_have_a_last_day(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords
) -> None:
    employee_id = uuid.uuid7()
    own_manager = factories.employees.build(
        **_in(org_a), id=employee_id, manager_employee_id=employee_id
    )
    assert await violated_constraint(db_session, own_manager) == "ck_employees_not_self_manager"

    active_with_last_day = factories.employees.build(**_in(org_a), left_on=date(2026, 6, 30))
    assert (
        await violated_constraint(db_session, active_with_last_day)
        == "ck_employees_left_on_matches_status"
    )


async def test_heads_and_leads_are_unique_among_active_employees(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords
) -> None:
    employees = factories.employees
    await insert(db_session, employees.build(**_in(org_a), is_department_head=True))
    await insert(
        db_session, employees.build(**_in(org_a), is_department_head=True, status="suspended")
    )
    second = employees.build(**_in(org_a), is_department_head=True)
    assert await violated_constraint(db_session, second) == "uq_employees_department_head"

    team = {"team_id": org_a.team_id, "is_team_lead": True}
    await insert(db_session, employees.build(**_in(org_a), **team))
    await insert(db_session, employees.build(**_in(org_a), **team, status="suspended"))
    assert await violated_constraint(db_session, employees.build(**_in(org_a), **team)) == (
        "uq_employees_team_lead"
    )


async def test_employee_codes_are_unique_in_the_deployment(
    db_session: AsyncSession, factories: StaffFactories, org_a: StaffRecords, org_b: StaffRecords
) -> None:
    taken = await db_session.get(Employee, org_a.employee_id)
    assert taken is not None
    record = factories.employees.build(**_in(org_b), employee_code=taken.employee_code)
    assert await violated_constraint(db_session, record) == "uq_employees_employee_code"


def test_every_mapped_constraint_exists() -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(CONSTRAINTS) <= schema_names()
