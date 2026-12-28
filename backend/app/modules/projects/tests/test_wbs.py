"""The work breakdown structure (D-136): in order, with codes, moved with what is under it."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.projects.enums import ProjectStatus
from app.modules.projects.services import wbs
from app.modules.projects.tests.support import PROJECTS, Delivery
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


class Structure:
    """The structure of one project over the API, whose parts are named by a letter."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, project_id: uuid.UUID) -> None:
        self.client, self.headers = client, caller.headers
        self.url = f"{PROJECTS}/{project_id}/wbs"
        self.items: dict[str, dict[str, Any]] = {}

    def _kept(self, response: httpx.Response) -> httpx.Response:
        if response.is_success:
            self.items = {item["name"]: item for item in response.json()["items"]}
        return response

    async def add(self, name: str, under: str | None = None, **body: Any) -> httpx.Response:
        parent = {"parent_id": self.items[under]["id"]} if under else {}
        body = {"name": name} | parent | body
        return self._kept(await self.client.post(self.url, json=body, headers=self.headers))

    async def change(self, which: str, **body: Any) -> httpx.Response:
        item = self.items[which]
        return self._kept(
            await self.client.patch(
                f"{self.url}/{item['id']}",
                json={"version": item["version"]} | body,
                headers=self.headers,
            )
        )

    async def remove(self, name: str) -> httpx.Response:
        url = f"{self.url}/{self.items[name]['id']}"
        return self._kept(await self.client.delete(url, headers=self.headers))

    @property
    def codes(self) -> dict[str, str]:
        return {name: item["code"] for name, item in self.items.items()}


@pytest.fixture
async def structure(client: httpx.AsyncClient, delivery: Delivery, manager: Caller) -> Structure:
    """A with B and C under it, and D under C, then E."""
    made = Structure(client, manager, await delivery.project(await delivery.person()))
    for name, under in (("A", None), ("B", "A"), ("C", "A"), ("D", "C"), ("E", None)):
        response = await made.add(name, under)
        assert response.status_code == 201, response.text
    return made


async def test_codes_follow_where_parts_stand(structure: Structure) -> None:
    assert structure.codes == {"A": "1", "B": "1.1", "C": "1.2", "D": "1.2.1", "E": "2"}
    assert list(structure.codes) == ["A", "B", "C", "D", "E"]
    await structure.add("F", position=1)
    assert structure.codes["A"] == "2"
    assert structure.codes["D"] == "2.2.1"


async def test_a_part_moves_with_what_is_under_it(structure: Structure) -> None:
    moved = await structure.change("C", parent_id=None, position=1)
    assert moved.status_code == 200, moved.text
    assert structure.codes == {"C": "1", "D": "1.1", "A": "2", "B": "2.1", "E": "3"}
    await structure.change("E", position=1)
    assert structure.codes["E"] == "1"
    renamed = await structure.change("D", name="D2")
    assert renamed.status_code == 200
    assert structure.codes["D2"] == "2.1"


async def test_a_part_never_goes_under_itself(structure: Structure) -> None:
    for parent in ("C", "D"):
        response = await structure.change("C", parent_id=structure.items[parent]["id"])
        assert field_errors(response) == {("parent_id", "invalid_reference")}


async def test_it_has_a_depth_and_a_size(
    structure: Structure, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(wbs, "MAX_DEPTH", 3)
    deeper = await structure.add("F", "D")
    assert error_code(deeper) == (409, "projects.wbs_too_deep")
    # C has D under it.
    moved = await structure.change("C", parent_id=structure.items["B"]["id"])
    assert error_code(moved) == (409, "projects.wbs_too_deep")
    monkeypatch.setattr(wbs, "MAX_ELEMENTS", 5)
    assert error_code(await structure.add("F")) == (409, "projects.plan_full")


async def test_only_an_empty_part_is_removed(structure: Structure, delivery: Delivery) -> None:
    assert error_code(await structure.remove("C")) == (409, "record_in_use")
    project_id = uuid.UUID(structure.url.split("/")[-2])
    await delivery.task(project_id, element_id=uuid.UUID(structure.items["D"]["id"]))
    assert error_code(await structure.remove("D")) == (409, "record_in_use")
    removed = await structure.remove("B")
    assert removed.status_code == 200, removed.text
    assert structure.codes == {"A": "1", "C": "1.1", "D": "1.1.1", "E": "2"}


async def test_parts_of_another_project_and_stale_versions_are_refused(
    structure: Structure, delivery: Delivery
) -> None:
    other = await delivery.element(await delivery.project(await delivery.person()))
    foreign = await structure.add("F", parent_id=str(other))
    assert field_errors(foreign) == {("parent_id", "invalid_reference")}
    stale = await structure.change("A", name="A2", version=9)
    assert error_code(stale) == (409, "version_conflict")


async def test_the_plan_of_a_project_that_is_over_stays(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.CLOSED)
    for part, body in (
        ("wbs", {"name": "Late"}),
        ("tasks", {"title": "Late"}),
        ("milestones", {"name": "Late", "due_on": "2030-01-31"}),
    ):
        url = f"{PROJECTS}/{project_id}/{part}"
        response = await client.post(url, json=body, headers=manager.headers)
        assert error_code(response) == (409, "projects.project_over")
