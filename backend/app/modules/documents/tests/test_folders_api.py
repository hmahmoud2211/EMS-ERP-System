"""Folders: the tree, its levels, and its limits (D-092)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.documents.enums import Confidentiality
from app.modules.documents.permissions import FOLDERS_MANAGE, RESTRICTED_VIEW, VIEW
from app.modules.documents.services.folders import MAX_DEPTH
from app.modules.documents.tests.support import Library
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

FOLDERS = "/api/v1/document-folders"
INTERNAL, CONFIDENTIAL, RESTRICTED = Confidentiality


@pytest.fixture
async def manager(library: Library) -> Caller:
    """Manages folders, and sees every level."""
    return library.caller(await library.person(), VIEW, FOLDERS_MANAGE, RESTRICTED_VIEW)


async def create(client: httpx.AsyncClient, caller: Caller, **body: Any) -> httpx.Response:
    return await client.post(
        FOLDERS, headers=caller.headers, json={"name": "Synthetic folder"} | body
    )


async def update(
    client: httpx.AsyncClient, caller: Caller, folder_id: uuid.UUID, **body: Any
) -> httpx.Response:
    return await client.patch(
        f"{FOLDERS}/{folder_id}", headers=caller.headers, json={"version": 1} | body
    )


async def read(client: httpx.AsyncClient, caller: Caller, folder_id: uuid.UUID) -> dict[str, Any]:
    response = await client.get(f"{FOLDERS}/{folder_id}", headers=caller.headers)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_a_folder_shows_the_way_to_it(client: httpx.AsyncClient, manager: Caller) -> None:
    top = (await create(client, manager, name="  Projects ")).json()
    middle = (await create(client, manager, name="Drawings", parent_id=top["id"])).json()
    response = await create(client, manager, name="As built", parent_id=middle["id"])
    assert response.status_code == 201, response.text
    body = response.json()
    assert top["name"] == "Projects"
    assert top["ancestors"] == []
    assert [each["name"] for each in body["ancestors"]] == ["Projects", "Drawings"]
    assert body["confidentiality"] == "internal"


async def test_lists_one_place_at_a_time(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    top = await library.folder("Projects")
    inside = await library.folder("Drawings", top)
    at_top = await client.get(
        FOLDERS, headers=manager.headers, params={"parent_id__isnull": "true"}
    )
    below = await client.get(FOLDERS, headers=manager.headers, params={"parent_id": str(top)})
    assert [item["id"] for item in at_top.json()["items"]] == [str(top)]
    assert [item["id"] for item in below.json()["items"]] == [str(inside)]


async def test_a_name_is_used_once_per_place_whatever_its_case(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    top = await library.folder("Projects")
    await library.folder("Drawings", top)
    for body in ({"name": "PROJECTS"}, {"name": "drawings", "parent_id": str(top)}):
        response = await create(client, manager, **body)
        assert error_code(response) == (409, "duplicate_record")
        assert field_errors(response) == {("name", "not_unique")}
    assert (await create(client, manager, name="Drawings")).status_code == 201


async def test_a_folder_is_never_less_confidential_than_its_parent(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    confidential = await library.folder("HR", level=CONFIDENTIAL)
    refused = await create(client, manager, parent_id=str(confidential))
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("confidentiality", "invalid_choice")}
    assert "less confidential" in refused.json()["error"]["details"][0]["message"]
    for level in (CONFIDENTIAL, RESTRICTED):
        response = await create(
            client, manager, name=level, parent_id=str(confidential), confidentiality=level
        )
        assert response.status_code == 201, response.text


async def test_moving_into_a_more_confidential_folder_needs_its_level(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    confidential = await library.folder("HR", level=CONFIDENTIAL)
    folder = await library.folder("Offers")
    refused = await update(client, manager, folder, parent_id=str(confidential))
    assert field_errors(refused) == {("confidentiality", "invalid_choice")}
    moved = await update(
        client, manager, folder, parent_id=str(confidential), confidentiality="confidential"
    )
    assert moved.status_code == 200, moved.text
    assert [each["id"] for each in moved.json()["ancestors"]] == [str(confidential)]


async def test_raising_a_folder_raises_those_inside(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    top = await library.folder("Top")
    child = await library.folder("Child", top)
    grandchild = await library.folder("Grandchild", child)
    secret = await library.folder("Secret", child, RESTRICTED)
    beside = await library.folder("Beside")
    raised = await update(client, manager, top, confidentiality="confidential")
    assert raised.json()["confidentiality"] == "confidential"
    levels = {
        folder: (await read(client, manager, folder))["confidentiality"]
        for folder in (child, grandchild, secret, beside)
    }
    assert levels == {
        child: "confidential",
        grandchild: "confidential",
        secret: "restricted",
        beside: "internal",
    }
    lowered = await update(client, manager, top, confidentiality="internal", version=2)
    assert lowered.status_code == 200, lowered.text
    # Lowering opens only the folder itself.
    assert (await read(client, manager, child))["confidentiality"] == "confidential"


async def test_managers_set_only_levels_they_see(
    client: httpx.AsyncClient, library: Library
) -> None:
    caller = library.caller(await library.person(), VIEW, FOLDERS_MANAGE)
    refused = await create(client, caller, confidentiality="confidential")
    assert field_errors(refused) == {("confidentiality", "invalid_choice")}
    assert "you can see" in refused.json()["error"]["details"][0]["message"]
    hidden = await library.folder("HR", level=CONFIDENTIAL)
    refused = await create(client, caller, parent_id=str(hidden))
    assert field_errors(refused) == {("parent_id", "invalid_reference")}
    assert error_code(await update(client, caller, hidden, name="Found")) == (404, "not_found")


async def test_a_folder_cannot_move_into_itself(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    top = await library.folder("Top")
    child = await library.folder("Child", top)
    grandchild = await library.folder("Grandchild", child)
    for target in (top, child, grandchild):
        response = await update(client, manager, top, parent_id=str(target))
        assert field_errors(response) == {("parent_id", "invalid_choice")}
    moved = await update(client, manager, grandchild, parent_id=None)
    assert moved.json()["parent_id"] is None


async def test_the_tree_has_a_greatest_depth(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    """A moved folder brings everything inside it."""
    chain = [await library.folder("Level 1")]
    for depth in range(2, MAX_DEPTH + 1):
        chain.append(await library.folder(f"Level {depth}", chain[-1]))
    refused = await create(client, manager, parent_id=str(chain[-1]))
    assert field_errors(refused) == {("parent_id", "out_of_range")}
    pair = await library.folder("Pair")
    await library.folder("Inside", pair)
    refused = await update(client, manager, pair, parent_id=str(chain[-2]))
    assert field_errors(refused) == {("parent_id", "out_of_range")}
    moved = await update(client, manager, pair, parent_id=str(chain[-3]))
    assert moved.status_code == 200, moved.text


async def test_only_an_empty_folder_is_deleted(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    with_folder, with_document = await library.folder("One"), await library.folder("Two")
    empty = await library.folder("Inside", with_folder)
    await library.document(await library.person(), folder_id=with_document)
    for folder_id in (with_folder, with_document):
        response = await client.delete(f"{FOLDERS}/{folder_id}", headers=manager.headers)
        assert error_code(response) == (409, "record_in_use")
    for folder_id in (empty, with_folder):
        response = await client.delete(f"{FOLDERS}/{folder_id}", headers=manager.headers)
        assert response.status_code == 204


async def test_a_stale_change_is_refused(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    folder = await library.folder()
    assert (await update(client, manager, folder, name="First")).status_code == 200
    response = await update(client, manager, folder, name="Second")
    assert error_code(response) == (409, "version_conflict")
