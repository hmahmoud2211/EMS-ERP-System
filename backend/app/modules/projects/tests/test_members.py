"""Who works on a project (D-135), and whom the module tells."""

import uuid

import httpx
import pytest

from app.modules.notifications.tests.support import told_about
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.services import members as member_service
from app.modules.projects.tests.support import PROJECTS, Delivery
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.jobs import dispatch


async def test_adds_renames_and_removes_a_member(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    engineer = await delivery.person()
    url = f"{PROJECTS}/{project_id}/members"
    body = {"employee_id": str(engineer.employee_id), "role": "Synthetic engineer"}
    added = await client.post(url, json=body, headers=manager.headers)
    assert added.status_code == 201, added.text
    [member] = added.json()["items"]
    assert (member["employee"]["id"], member["role"]) == (body["employee_id"], body["role"])
    twice = await client.post(url, json=body, headers=manager.headers)
    assert error_code(twice) == (409, "projects.already_member")
    renamed = await client.patch(
        f"{url}/{member['id']}", json={"version": 1, "role": None}, headers=manager.headers
    )
    assert renamed.json()["items"][0]["role"] is None
    stale = await client.patch(
        f"{url}/{member['id']}", json={"version": 1, "role": "Late"}, headers=manager.headers
    )
    assert error_code(stale) == (409, "version_conflict")
    removed = await client.delete(f"{url}/{member['id']}", headers=manager.headers)
    assert removed.json() == {"items": []}


async def test_only_active_employees_of_the_organization_join(
    client: httpx.AsyncClient, delivery: Delivery, elsewhere: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    for employee_id in (uuid.uuid7(), (await elsewhere.person()).employee_id):
        response = await client.post(
            f"{PROJECTS}/{project_id}/members",
            json={"employee_id": str(employee_id)},
            headers=manager.headers,
        )
        assert field_errors(response) == {("employee_id", "invalid_reference")}


async def test_a_full_team_and_a_project_that_is_over_take_nobody(
    client: httpx.AsyncClient,
    delivery: Delivery,
    manager: Caller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(member_service, "MAX_MEMBERS", 1)
    owner = await delivery.person()
    full = await delivery.project(owner)
    await delivery.member(full, owner)
    over = await delivery.project(owner, ProjectStatus.CLOSED)
    body = {"employee_id": str((await delivery.person()).employee_id)}
    for project_id, code in ((full, "projects.team_full"), (over, "projects.project_over")):
        response = await client.post(
            f"{PROJECTS}/{project_id}/members", json=body, headers=manager.headers
        )
        assert error_code(response) == (409, code)


async def test_tells_the_manager_and_the_members_somebody_else_chose(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, registry: ModuleRegistry
) -> None:
    chosen, engineer, removed = [await delivery.person() for _ in range(3)]
    body = await delivery.body(await delivery.signed(chosen), manager_user_id=str(chosen.user_id))
    created = await client.post(PROJECTS, json=body, headers=manager.headers)
    assert created.status_code == 201, created.text
    project_id = uuid.UUID(created.json()["id"])
    url = f"{PROJECTS}/{project_id}/members"
    for person in (engineer, removed):
        added = await client.post(
            url, json={"employee_id": str(person.employee_id)}, headers=manager.headers
        )
        assert added.status_code == 201, added.text
    # Gone before anybody was told.
    await client.delete(f"{url}/{added.json()['items'][-1]['id']}", headers=manager.headers)
    await dispatch(delivery.session, registry)
    told = await told_about(delivery.session, project_id)
    assert {(each.recipient_user_id, each.link) for each in told} == {
        (chosen.user_id, f"/projects/{project_id}"),
        (engineer.user_id, f"/projects/{project_id}"),
    }


async def test_nobody_is_told_what_they_did_themselves(
    client: httpx.AsyncClient, delivery: Delivery, registry: ModuleRegistry
) -> None:
    person = await delivery.person()
    caller = delivery.caller(
        person, "projects.view", "projects.create", "projects.members.manage", "contracts.view"
    )
    body = await delivery.body(await delivery.signed(person))
    created = await client.post(PROJECTS, json=body, headers=caller.headers)
    project_id = uuid.UUID(created.json()["id"])
    added = await client.post(
        f"{PROJECTS}/{project_id}/members",
        json={"employee_id": str(person.employee_id)},
        headers=caller.headers,
    )
    assert added.status_code == 201, added.text
    await dispatch(delivery.session, registry)
    assert await told_about(delivery.session, project_id) == []
