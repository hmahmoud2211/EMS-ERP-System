"""The department tree: paths, subtree moves, cycles, branch limits, and status rules."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import Department
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.modules.organizations.tests.helpers import error_code, field_errors
from tests.support.access import Caller

URL = "/api/v1/departments"


@dataclass(frozen=True)
class Tree:
    """Departments `a > b > c` and a separate root `d`, none limited to a branch."""

    a: uuid.UUID
    b: uuid.UUID
    c: uuid.UUID
    d: uuid.UUID


@pytest.fixture
async def tree(db_session: AsyncSession, factories: StructureFactories, org_a: OrgRecords) -> Tree:
    departments = factories.departments
    a = await departments.create(db_session, organization_id=org_a.organization_id)
    b = await departments.create(db_session, parent=a)
    c = await departments.create(db_session, parent=b)
    d = await departments.create(db_session, organization_id=org_a.organization_id)
    result = Tree(a.id, b.id, c.id, d.id)
    await db_session.commit()
    return result


async def _paths(session: AsyncSession, *ids: uuid.UUID) -> list[str]:
    rows = await session.execute(
        select(Department.id, Department.path).where(Department.id.in_(ids))
    )
    paths: dict[uuid.UUID, str] = {row.id: row.path for row in rows}
    return [paths[department_id] for department_id in ids]


async def _patch(
    client: httpx.AsyncClient, caller: Caller, department_id: uuid.UUID, **changes: Any
) -> httpx.Response:
    url = f"{URL}/{department_id}"
    current = (await client.get(url, headers=caller.headers)).json()
    body = {"version": current["version"]} | {k: str(v) if v else v for k, v in changes.items()}
    return await client.patch(url, headers=caller.headers, json=body)


async def _action(
    client: httpx.AsyncClient, caller: Caller, url: str, action: str
) -> httpx.Response:
    current = (await client.get(url, headers=caller.headers)).json()
    return await client.post(
        f"{url}/actions/{action}", headers=caller.headers, json={"version": current["version"]}
    )


async def test_creates_departments_with_their_path(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession
) -> None:
    root = await client.post(URL, headers=admin.headers, json={"code": "eng", "name_en": "Eng"})
    assert root.status_code == 201
    root_id = uuid.UUID(root.json()["id"])
    body = {"code": "ENG-AUT", "name_ar": "الأتمتة", "parent_id": str(root_id)}
    child = await client.post(URL, headers=admin.headers, json=body)
    assert child.status_code == 201
    assert child.json()["parent"] == {
        "id": str(root_id),
        "code": "ENG",
        "name_en": "Eng",
        "name_ar": None,
    }
    child_id = uuid.UUID(child.json()["id"])
    assert await _paths(db_session, root_id, child_id) == [
        f"/{root_id}/",
        f"/{root_id}/{child_id}/",
    ]


async def test_moving_a_department_moves_its_subtree(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession, tree: Tree
) -> None:
    moved = await _patch(client, admin, tree.b, parent_id=tree.d)
    assert moved.status_code == 200
    assert moved.json()["parent"]["id"] == str(tree.d)
    assert await _paths(db_session, tree.a, tree.b, tree.c) == [
        f"/{tree.a}/",
        f"/{tree.d}/{tree.b}/",
        f"/{tree.d}/{tree.b}/{tree.c}/",
    ]

    root = await _patch(client, admin, tree.b, parent_id=None)
    assert root.json()["parent"] is None
    assert await _paths(db_session, tree.b, tree.c) == [f"/{tree.b}/", f"/{tree.b}/{tree.c}/"]


@pytest.mark.parametrize("new_parent", ["a", "b", "c"])
async def test_a_department_cannot_move_into_its_own_subtree(
    client: httpx.AsyncClient,
    admin: Caller,
    db_session: AsyncSession,
    tree: Tree,
    new_parent: str,
) -> None:
    before = await _paths(db_session, tree.a, tree.b, tree.c)
    response = await _patch(client, admin, tree.a, parent_id=getattr(tree, new_parent))
    assert error_code(response) == (422, "organizations.hierarchy_cycle")
    assert await _paths(db_session, tree.a, tree.b, tree.c) == before


async def test_a_sub_department_stays_in_its_parents_branch(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    """Organization A's department is limited to its branch (see `organization_with_structure`)."""
    parent = str(org_a.department_id)
    unlimited = {"code": "SUB", "name_en": "Sub", "parent_id": parent}
    refused = await client.post(URL, headers=admin.headers, json=unlimited)
    assert error_code(refused) == (422, "organizations.department_branch_mismatch")

    limited = unlimited | {"branch_id": str(org_a.branch_id)}
    assert (await client.post(URL, headers=admin.headers, json=limited)).status_code == 201

    other_branch = await client.post(
        "/api/v1/branches", headers=admin.headers, json={"code": "B2", "name_en": "Second"}
    )
    moved = await _patch(client, admin, org_a.department_id, branch_id=other_branch.json()["id"])
    assert error_code(moved) == (422, "organizations.department_branch_mismatch")
    widened = await _patch(client, admin, org_a.department_id, branch_id=None)
    assert widened.json()["branch"] is None  # Children may be narrower than their parent.


async def test_references_must_be_active(
    client: httpx.AsyncClient, admin: Caller, tree: Tree, org_a: OrgRecords
) -> None:
    await _action(client, admin, f"{URL}/{tree.d}", "deactivate")
    body = {"code": "NEW", "name_en": "New", "parent_id": str(tree.d)}
    response = await client.post(URL, headers=admin.headers, json=body)
    assert field_errors(response) == {("parent_id", "inactive_reference")}

    moved = await _patch(client, admin, tree.c, parent_id=tree.d)
    assert field_errors(moved) == {("parent_id", "inactive_reference")}


async def test_deactivation_waits_for_active_dependents(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    """Sub-departments, teams, and positions must be deactivated or moved first."""
    department = f"{URL}/{org_a.department_id}"
    blocked = await _action(client, admin, department, "deactivate")
    assert error_code(blocked) == (409, "organizations.active_dependents")
    await _action(client, admin, f"/api/v1/teams/{org_a.team_id}", "deactivate")
    still_blocked = await _action(client, admin, department, "deactivate")
    assert error_code(still_blocked) == (409, "organizations.active_dependents")
    await _action(client, admin, f"/api/v1/job-positions/{org_a.position_id}", "deactivate")
    assert (await _action(client, admin, department, "deactivate")).status_code == 200

    parent = await _action(client, admin, f"{URL}/{tree.a}", "deactivate")
    assert error_code(parent) == (409, "organizations.active_dependents")


async def test_activation_needs_an_active_parent_and_branch(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    for department_id in (tree.c, tree.b):
        await _action(client, admin, f"{URL}/{department_id}", "deactivate")
    orphan = await _action(client, admin, f"{URL}/{tree.c}", "activate")
    assert error_code(orphan) == (409, "organizations.parent_inactive")

    department = f"{URL}/{org_a.department_id}"
    for url in (f"/api/v1/teams/{org_a.team_id}", f"/api/v1/job-positions/{org_a.position_id}"):
        await _action(client, admin, url, "deactivate")
    await _action(client, admin, department, "deactivate")
    branch = await _action(client, admin, f"/api/v1/branches/{org_a.branch_id}", "deactivate")
    assert branch.json()["status"] == "inactive"
    blocked = await _action(client, admin, department, "activate")
    assert error_code(blocked) == (409, "organizations.parent_inactive")


async def test_deletes_only_an_unreferenced_department(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    for department_id in (org_a.department_id, tree.b):  # Teams and sub-departments refer to them.
        in_use = await client.delete(f"{URL}/{department_id}", headers=admin.headers)
        assert error_code(in_use) == (409, "record_in_use")
    assert (await client.delete(f"{URL}/{tree.c}", headers=admin.headers)).status_code == 204


async def test_filters_the_tree(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    roots = await client.get(URL, headers=admin.headers, params={"parent_id__isnull": "true"})
    assert {item["id"] for item in roots.json()["items"]} == {
        str(org_a.department_id),
        str(tree.a),
        str(tree.d),
    }
    children = await client.get(URL, headers=admin.headers, params={"parent_id": str(tree.a)})
    assert [item["id"] for item in children.json()["items"]] == [str(tree.b)]
