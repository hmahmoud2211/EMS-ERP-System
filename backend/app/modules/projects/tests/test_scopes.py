"""Whose projects a narrow grant reaches (D-135, PERMISSIONS §3), what they are worth, and what
the real resolver makes of the `project` scope."""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import AssignmentScope
from app.modules.access.tests.factories import assign, template_id
from app.modules.approvals.tests.support import Person
from app.modules.organizations.interface import Department
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.permissions import COSTS_VIEW, CREATE, UPDATE, VIEW
from app.modules.projects.tests.support import PROJECTS, Delivery, works_on
from app.shared.services.scope import Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def _listed(client: httpx.AsyncClient, caller: Caller) -> set[uuid.UUID]:
    response = await client.get(PROJECTS, headers=caller.headers)
    assert response.status_code == 200, response.text
    return {uuid.UUID(item["id"]) for item in response.json()["items"]}


async def test_a_branch_or_a_department_reaches_its_projects(
    client: httpx.AsyncClient, delivery: Delivery
) -> None:
    """The project's own, or those of a manager who works there."""
    staff = delivery.office.staff
    account = await staff.factories.users.create(delivery.session)
    outsider = Person(account.id, uuid.uuid7())  # Works in no branch or department.
    other = await staff.department()
    inside = await delivery.project(outsider)
    outside = await delivery.project(outsider, department_id=other, branch_id=None)
    managed_from_there = await delivery.project(
        await delivery.person(), department_id=other, branch_id=None
    )
    department = await delivery.session.get_one(Department, other)
    for reach, expected in (
        (Reach(branch_ids=frozenset({delivery.branch_id})), {inside, managed_from_there}),
        (Reach(department_paths=frozenset({department.path})), {outside, managed_from_there}),
    ):
        caller = delivery.caller(await delivery.person(), VIEW, over=reach)
        assert await _listed(client, caller) == expected
    nothing = delivery.caller(await delivery.person(), VIEW, over=Reach())
    assert await _listed(client, nothing) == set()


async def test_whoever_looks_after_the_contract_sees_its_project_only(
    client: httpx.AsyncClient, delivery: Delivery
) -> None:
    seller, manager = await delivery.person(), await delivery.person()
    project_id = await delivery.project(manager, contract_owner=seller)
    await delivery.project(manager)
    caller = delivery.caller(seller, VIEW, UPDATE, COSTS_VIEW, over=works_on(seller))
    assert await _listed(client, caller) == {project_id}
    read = await client.get(f"{PROJECTS}/{project_id}", headers=caller.headers)
    assert (read.json()["can_update"], read.json()["can_see_costs"]) == (False, False)
    assert "contract_value" not in read.json()
    response = await client.patch(
        f"{PROJECTS}/{project_id}", json={"version": 1, "name": "Mine"}, headers=caller.headers
    )
    assert error_code(response) == (403, "permission_denied")


async def test_a_project_manager_starts_projects_for_themselves_only(
    client: httpx.AsyncClient, delivery: Delivery
) -> None:
    person, colleague = await delivery.person(), await delivery.person()
    delivery.caller(person, "contracts.view")
    caller = delivery.caller(person, VIEW, CREATE, over=works_on(person))
    body = await delivery.body(await delivery.signed(colleague))
    refused = await client.post(
        PROJECTS, json=body | {"manager_user_id": str(colleague.user_id)}, headers=caller.headers
    )
    assert field_errors(refused) == {("manager_user_id", "invalid_reference")}
    created = await client.post(PROJECTS, json=body, headers=caller.headers)
    assert created.status_code == 201, created.text
    assert created.json()["manager"]["id"] == str(person.user_id)


async def test_every_employee_reaches_the_projects_they_work_on(
    resolving_client: httpx.AsyncClient, delivery: Delivery, elsewhere: Delivery
) -> None:
    """Through the employee template: as a member or the manager, in this organization alone."""
    person, colleague = await delivery.person(), await delivery.person()
    member_of = await delivery.project(colleague)
    await delivery.member(member_of, person)
    managed = await delivery.project(person)
    unrelated = await delivery.project(colleague)
    abroad = await elsewhere.project(await elsewhere.person())
    caller = Caller(person.user_id, delivery.organization_id)
    assert await _listed(resolving_client, caller) == {member_of, managed}
    for project_id in (unrelated, abroad):
        response = await resolving_client.get(f"{PROJECTS}/{project_id}", headers=caller.headers)
        assert error_code(response) == (404, "not_found")
    read = await resolving_client.get(f"{PROJECTS}/{member_of}", headers=caller.headers)
    assert "contract_value" not in read.json()
    assert read.json()["can_update"] is False


@pytest.mark.parametrize("manages", [True, False])
async def test_the_project_manager_role_changes_what_it_works_on(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    delivery: Delivery,
    manages: bool,
) -> None:
    person, colleague = await delivery.person(), await delivery.person()
    role_id = await template_id(db_session, "project_manager")
    await assign(db_session, person.user_id, role_id, delivery.organization_id)
    project_id = await delivery.project(person if manages else colleague)
    caller = Caller(person.user_id, delivery.organization_id)
    response = await resolving_client.patch(
        f"{PROJECTS}/{project_id}",
        json={"version": 1, "name": "Synthetic new name"},
        headers=caller.headers,
    )
    assert response.status_code == (200 if manages else 404), response.text
    if manages:
        assert response.json()["contract_value"]["amount"] == "1000.0000"


async def test_a_role_over_one_project_reaches_that_one_alone(
    resolving_client: httpx.AsyncClient, db_session: AsyncSession, delivery: Delivery
) -> None:
    """Whoever works on it. They start no project by it, nor hand it over (D-139)."""
    person, colleague = await delivery.person(), await delivery.person()
    project_id = await delivery.project(colleague)
    other = await delivery.project(colleague)
    await delivery.member(other, person)
    role_id = await template_id(db_session, "project_manager")
    over = (AssignmentScope.PROJECT, project_id)
    await assign(db_session, person.user_id, role_id, delivery.organization_id, *over)
    await db_session.commit()
    caller = Caller(person.user_id, delivery.organization_id)
    # The other one as its member, which changes nothing there.
    assert await _listed(resolving_client, caller) == {project_id, other}
    for each, expected in ((project_id, 200), (other, 403)):
        changed = await resolving_client.patch(
            f"{PROJECTS}/{each}", json={"version": 1, "name": "Mine"}, headers=caller.headers
        )
        assert changed.status_code == expected, changed.text
    body = await delivery.body(uuid.uuid7(), name="Synthetic side project")
    del body["contract_id"]
    started = await resolving_client.post(PROJECTS, json=body, headers=caller.headers)
    assert field_errors(started) == {("manager_user_id", "invalid_reference")}


async def test_a_role_is_assigned_over_a_project_that_goes_on(
    client: httpx.AsyncClient, db_session: AsyncSession, delivery: Delivery, elsewhere: Delivery
) -> None:
    person, colleague = await delivery.person(), await delivery.person()
    admin = delivery.caller(person, "access.assignments.manage")
    role_id = await template_id(db_session, "project_engineer")

    async def assigned(project_id: uuid.UUID | None) -> httpx.Response:
        body = {
            "user_id": str(colleague.user_id),
            "role_id": str(role_id),
            "scope_type": "project",
            "scope_id": str(project_id) if project_id else None,
        }
        return await client.post("/api/v1/role-assignments", json=body, headers=admin.headers)

    given = await assigned(await delivery.project(person, ProjectStatus.ACTIVE))
    assert given.status_code == 201, given.text
    assert given.json()["scope_type"] == "project"
    closed = await delivery.project(person, ProjectStatus.CLOSED)
    foreign = await elsewhere.project(await elsewhere.person())
    for project_id, code in (
        (None, "required"),
        (closed, "inactive_reference"),
        (foreign, "invalid_reference"),
        (uuid.uuid7(), "invalid_reference"),
    ):
        assert field_errors(await assigned(project_id)) == {("scope_id", code)}
