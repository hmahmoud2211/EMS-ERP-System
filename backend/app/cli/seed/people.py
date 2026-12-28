"""Synthetic people: an account, an employee record linked to it, and the roles each one holds."""

import uuid

from sqlalchemy import select

from app.cli.inputs import CliError
from app.cli.seed.data import EMAIL_DOMAIN, JOINED_ON, PEOPLE, Person, Role
from app.cli.seed.seeding import Seeding
from app.modules.access.enums import AssignmentScope
from app.modules.access.permissions import ASSIGNMENTS_MANAGE
from app.modules.access.schemas.assignments import AssignmentCreate
from app.modules.access.services.assignments import AssignmentService
from app.modules.access.services.provisioning import live_assignment_exists, template_role_id
from app.modules.employees.models import Employee
from app.modules.employees.permissions import CREATE as CREATE_EMPLOYEE
from app.modules.employees.schemas.employees import EmployeeCreate
from app.modules.employees.services.employees import EmployeeService
from app.modules.users.interface import find_user_id_by_email
from app.modules.users.permissions import CREATE as CREATE_USER
from app.modules.users.schemas.users import UserCreate
from app.modules.users.services.accounts import UserAdminService
from app.modules.users.services.passwords import passwords_for


def email_of(person: Person) -> str:
    return f"{person.email}@{EMAIL_DOMAIN}"


async def seed_people(seeding: Seeding) -> None:
    for person in PEOPLE:
        user_id = await _account(seeding, person)
        await _employee(seeding, person, user_id)
        for role in person.roles:
            await _assign(seeding, user_id, role)


async def _account(seeding: Seeding, person: Person) -> uuid.UUID:
    email = email_of(person)
    user_id = await find_user_id_by_email(seeding.session, email)
    if user_id is None:
        payload = UserCreate(
            email=email,
            display_name=person.name_en,
            password=seeding.password(),
            must_change_password=False,
        )
        service = UserAdminService(
            seeding.session, seeding.access(CREATE_USER), seeding.runtime.memberships
        )
        user_id = (await service.create(payload, passwords_for(seeding.runtime.settings))).id
        seeding.created["accounts"] += 1
    seeding.ids[email] = user_id
    return user_id


async def _employee(seeding: Seeding, person: Person, user_id: uuid.UUID) -> None:
    statement = select(Employee.id).where(
        Employee.organization_id == seeding.organization_id,
        Employee.employee_code == person.code,
    )
    employee_id = (await seeding.session.execute(statement)).scalar_one_or_none()
    if employee_id is None:
        ids = seeding.ids
        payload = EmployeeCreate(
            employee_code=person.code,
            full_name_en=person.name_en,
            full_name_ar=person.name_ar,
            work_email=email_of(person),
            branch_id=ids[person.branch],
            department_id=ids[person.department],
            team_id=ids[person.team] if person.team else None,
            job_position_id=ids[person.position],
            manager_employee_id=ids[person.manager] if person.manager else None,
            user_id=user_id,
            is_department_head=person.head,
            is_team_lead=person.lead,
            joined_on=JOINED_ON,
        )
        service = EmployeeService(seeding.session, seeding.access(CREATE_EMPLOYEE))
        employee_id = (await service.create(payload)).id
        seeding.created["employees"] += 1
    seeding.ids[person.code] = employee_id


async def _assign(seeding: Seeding, user_id: uuid.UUID, role: Role) -> None:
    if role.department is None:
        await assign_role(seeding, user_id, role.template)
    else:
        over = (AssignmentScope.DEPARTMENT, seeding.ids[role.department])
        await assign_role(seeding, user_id, role.template, *over)


async def assign_role(
    seeding: Seeding,
    user_id: uuid.UUID,
    template: str,
    scope_type: AssignmentScope = AssignmentScope.ORGANIZATION,
    scope_id: uuid.UUID | None = None,
) -> None:
    """Unless they already hold it there."""
    role_id = await template_role_id(seeding.session, template)
    if role_id is None:
        msg = f"The template {template} is missing; run the migrations."
        raise CliError(msg)
    if await live_assignment_exists(
        seeding.session, user_id, role_id, seeding.organization_id, scope_id
    ):
        return
    payload = AssignmentCreate(
        user_id=user_id, role_id=role_id, scope_type=scope_type, scope_id=scope_id
    )
    runtime = seeding.runtime
    service = AssignmentService(
        seeding.session,
        seeding.access(ASSIGNMENTS_MANAGE),
        runtime.memberships,
        runtime.registry.project_standing,
    )
    await service.create(payload)
    seeding.created["role assignments"] += 1
