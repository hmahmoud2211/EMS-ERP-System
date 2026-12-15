"""Cost centers: the tree, its status rules, and the departments whose costs go to one."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import CostCenter
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

URL = "/api/v1/cost-centers"
DEPARTMENTS = "/api/v1/departments"


@dataclass(frozen=True)
class Tree:
    """Cost centers `a > b > c`, and `d` at the top."""

    a: uuid.UUID
    b: uuid.UUID
    c: uuid.UUID
    d: uuid.UUID


@pytest.fixture
async def tree(db_session: AsyncSession, factories: StructureFactories, org_a: OrgRecords) -> Tree:
    centers = factories.cost_centers
    a = await centers.create(db_session, organization_id=org_a.organization_id)
    b = await centers.create(db_session, parent=a)
    c = await centers.create(db_session, parent=b)
    d = await centers.create(db_session, organization_id=org_a.organization_id)
    result = Tree(a.id, b.id, c.id, d.id)
    await db_session.commit()
    return result


async def _paths(session: AsyncSession, *ids: uuid.UUID) -> list[str]:
    rows = await session.execute(
        select(CostCenter.id, CostCenter.path).where(CostCenter.id.in_(ids))
    )
    paths: dict[uuid.UUID, str] = {row.id: row.path for row in rows}
    return [paths[cost_center_id] for cost_center_id in ids]


async def _patch(client: httpx.AsyncClient, caller: Caller, url: str, **body: Any) -> Any:
    current = (await client.get(url, headers=caller.headers)).json()
    changes = {key: str(value) if value else value for key, value in body.items()}
    payload = {"version": current["version"]} | changes
    return await client.patch(url, headers=caller.headers, json=payload)


async def _action(
    client: httpx.AsyncClient, caller: Caller, url: str, action: str
) -> httpx.Response:
    current = (await client.get(url, headers=caller.headers)).json()
    return await client.post(
        f"{url}/actions/{action}", headers=caller.headers, json={"version": current["version"]}
    )


async def test_creates_cost_centers_with_their_path(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession
) -> None:
    top = await client.post(URL, headers=admin.headers, json={"code": "prj", "name_en": "Projects"})
    assert top.status_code == 201
    top_id = uuid.UUID(top.json()["id"])
    assert top.headers["Location"].endswith(f"{URL}/{top_id}")
    body = {"code": "PRJ-WTR", "name_ar": "مشروعات المياه", "parent_id": str(top_id)}
    under = (await client.post(URL, headers=admin.headers, json=body)).json()
    assert (under["code"], under["name_en"], under["name_ar"], under["status"]) == (
        "PRJ-WTR",
        None,
        "مشروعات المياه",
        "active",
    )
    assert under["parent"] == {
        "id": str(top_id),
        "code": "PRJ",
        "name_en": "Projects",
        "name_ar": None,
    }
    under_id = uuid.UUID(under["id"])
    assert await _paths(db_session, top_id, under_id) == [
        f"/{top_id}/",
        f"/{top_id}/{under_id}/",
    ]


async def test_needs_a_name_and_a_code_of_its_own(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    unnamed = await client.post(URL, headers=admin.headers, json={"code": "X1"})
    assert field_errors(unnamed) == {("name_en", "required"), ("name_ar", "required")}
    current = (await client.get(f"{URL}/{org_a.cost_center_id}", headers=admin.headers)).json()
    body = {"code": current["code"].lower(), "name_en": "Same code"}
    taken = await client.post(URL, headers=admin.headers, json=body)
    assert taken.status_code == 409
    assert field_errors(taken) == {("code", "not_unique")}


async def test_moving_a_cost_center_moves_its_subtree(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession, tree: Tree
) -> None:
    moved = await _patch(client, admin, f"{URL}/{tree.b}", parent_id=tree.d)
    assert moved.json()["parent"]["id"] == str(tree.d)
    assert await _paths(db_session, tree.a, tree.b, tree.c) == [
        f"/{tree.a}/",
        f"/{tree.d}/{tree.b}/",
        f"/{tree.d}/{tree.b}/{tree.c}/",
    ]
    assert (await _patch(client, admin, f"{URL}/{tree.b}", parent_id=None)).status_code == 200
    assert await _paths(db_session, tree.b, tree.c) == [f"/{tree.b}/", f"/{tree.b}/{tree.c}/"]


async def test_a_cost_center_cannot_move_under_itself(
    client: httpx.AsyncClient, admin: Caller, tree: Tree
) -> None:
    for parent in (tree.a, tree.c):
        response = await _patch(client, admin, f"{URL}/{tree.a}", parent_id=parent)
        assert error_code(response) == (422, "organizations.hierarchy_cycle")


async def test_a_parent_must_be_active(
    client: httpx.AsyncClient, admin: Caller, tree: Tree
) -> None:
    assert (await _action(client, admin, f"{URL}/{tree.d}", "deactivate")).status_code == 200
    body = {"code": "NEW", "name_en": "New", "parent_id": str(tree.d)}
    created = await client.post(URL, headers=admin.headers, json=body)
    assert field_errors(created) == {("parent_id", "inactive_reference")}
    moved = await _patch(client, admin, f"{URL}/{tree.a}", parent_id=tree.d)
    assert field_errors(moved) == {("parent_id", "inactive_reference")}


async def test_status_follows_the_tree(
    client: httpx.AsyncClient, admin: Caller, tree: Tree
) -> None:
    blocked = await _action(client, admin, f"{URL}/{tree.b}", "deactivate")
    assert error_code(blocked) == (409, "organizations.active_dependents")
    for cost_center in (tree.c, tree.b):
        done = await _action(client, admin, f"{URL}/{cost_center}", "deactivate")
        assert done.json()["status"] == "inactive"
    orphan = await _action(client, admin, f"{URL}/{tree.c}", "activate")
    assert error_code(orphan) == (409, "organizations.parent_inactive")
    for cost_center in (tree.b, tree.c):
        assert (await _action(client, admin, f"{URL}/{cost_center}", "activate")).is_success


async def test_a_department_names_its_usual_cost_center(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    """The cost center then stays active, and can't be deleted, while the department uses it."""
    department = f"{DEPARTMENTS}/{org_a.department_id}"
    updated = await _patch(client, admin, department, cost_center_id=tree.d)
    assert updated.json()["cost_center"]["id"] == str(tree.d)
    body = {"code": "D-CC", "name_en": "With costs", "cost_center_id": str(tree.c)}
    created = await client.post(DEPARTMENTS, headers=admin.headers, json=body)
    assert created.json()["cost_center"]["id"] == str(tree.c)

    for cost_center in (tree.c, tree.d):
        refused = await _action(client, admin, f"{URL}/{cost_center}", "deactivate")
        assert error_code(refused) == (409, "organizations.active_dependents")
        in_use = await client.delete(f"{URL}/{cost_center}", headers=admin.headers)
        assert error_code(in_use) == (409, "record_in_use")

    cleared = await _patch(client, admin, department, cost_center_id=None)
    assert cleared.json()["cost_center"] is None
    assert (await _action(client, admin, f"{URL}/{tree.d}", "deactivate")).is_success
    for url, change in ((department, "update"), (DEPARTMENTS, "create")):
        body = {"cost_center_id": str(tree.d)}
        if change == "update":
            response = await _patch(client, admin, url, **body)
        else:
            response = await client.post(
                url, headers=admin.headers, json=body | {"code": "D2", "name_en": "Two"}
            )
        assert field_errors(response) == {("cost_center_id", "inactive_reference")}


async def test_an_inactive_cost_center_may_stay_named(
    client: httpx.AsyncClient,
    admin: Caller,
    db_session: AsyncSession,
    factories: StructureFactories,
    org_a: OrgRecords,
) -> None:
    """Changing something else about the department doesn't check it again."""
    retired = await factories.cost_centers.create(
        db_session, organization_id=org_a.organization_id, status="inactive"
    )
    department = await factories.departments.create(
        db_session, organization_id=org_a.organization_id, cost_center_id=retired.id
    )
    url = f"{DEPARTMENTS}/{department.id}"
    await db_session.commit()
    assert (await _patch(client, admin, url, name_en="Renamed")).status_code == 200


async def test_deletes_only_an_unreferenced_cost_center(
    client: httpx.AsyncClient, admin: Caller, tree: Tree
) -> None:
    in_use = await client.delete(f"{URL}/{tree.b}", headers=admin.headers)
    assert error_code(in_use) == (409, "record_in_use")
    assert (await client.delete(f"{URL}/{tree.c}", headers=admin.headers)).status_code == 204
    assert (await client.delete(f"{URL}/{tree.b}", headers=admin.headers)).status_code == 204


async def test_filters_and_searches_the_tree(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords, tree: Tree
) -> None:
    top = await client.get(URL, headers=admin.headers, params={"parent_id__isnull": "true"})
    assert {item["id"] for item in top.json()["items"]} == {
        str(org_a.cost_center_id),
        str(tree.a),
        str(tree.d),
    }
    under = await client.get(URL, headers=admin.headers, params={"parent_id": str(tree.a)})
    assert [item["id"] for item in under.json()["items"]] == [str(tree.b)]
    code = under.json()["items"][0]["code"]
    named = await client.get(URL, headers=admin.headers, params={"q": code.lower()})
    assert [item["id"] for item in named.json()["items"]] == [str(tree.b)]
