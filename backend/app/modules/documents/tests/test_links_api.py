"""Library documents linked to other modules' records (D-125), with the synthetic shelves."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.approvals.tests.support import Person
from app.modules.documents.enums import Confidentiality
from app.modules.documents.interface import has_documents
from app.modules.documents.models import Document
from app.modules.documents.permissions import CONFIDENTIAL_VIEW, CREATE, DELETE, VIEW
from app.modules.documents.tests.shelves import SHELF, Shelves, link
from app.modules.documents.tests.support import DOCUMENTS, MODULES, Library
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

INTERNAL, CONFIDENTIAL, _ = Confidentiality
LINKS = "/api/v1/document-links"


async def shown(client: httpx.AsyncClient, caller: Caller, shelf_id: uuid.UUID) -> list[uuid.UUID]:
    """The documents the shelf shows the caller, in their order."""
    params = {"record_type": SHELF, "record_id": str(shelf_id)}
    response = await client.get(LINKS, params=params, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["document"]["id"]) for item in response.json()["items"]]


async def linked(library: Library, shelf_id: uuid.UUID, owner: Person, **values: Any) -> uuid.UUID:
    document_id = await library.document(owner, **values)
    await link(library.session, library.organization_id, document_id, shelf_id)
    return document_id


def body(document_id: uuid.UUID, shelf_id: uuid.UUID) -> dict[str, str]:
    return {"document_id": str(document_id), "record_type": SHELF, "record_id": str(shelf_id)}


async def test_a_record_shows_its_internal_documents_and_those_its_reader_reads_anyway(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    owner, person = await library.person(), await library.person()
    shelf_id = shelves.shelf(readers=(person,))
    internal = await linked(library, shelf_id, owner)
    confidential = await linked(library, shelf_id, owner, confidentiality=CONFIDENTIAL)
    closed_folder = await library.folder(level=CONFIDENTIAL)
    in_closed_folder = await linked(library, shelf_id, owner, folder_id=closed_folder)
    await library.document(owner)  # In the library, on no shelf.
    other_shelf = shelves.shelf(readers=(person,))
    await linked(library, other_shelf, owner)

    assert await shown(client, library.caller(person), shelf_id) == [internal]
    allowed = library.caller(person, VIEW, CONFIDENTIAL_VIEW)
    assert await shown(client, allowed, shelf_id) == [in_closed_folder, confidential, internal]


async def test_a_record_the_caller_does_not_see_shows_nothing(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    owner, person = await library.person(), await library.person()
    theirs = shelves.shelf(readers=(owner,))
    await linked(library, theirs, owner)
    caller = library.caller(person, VIEW)
    for record_type, record_id in [(SHELF, theirs), (SHELF, uuid.uuid7()), ("tests.box", theirs)]:
        params = {"record_type": record_type, "record_id": str(record_id)}
        response = await client.get(LINKS, params=params, headers=caller.headers)
        assert error_code(response) == (404, "not_found")


async def test_an_internal_document_opens_through_its_record_and_changes_nothing(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    """Its page, its versions, and its file, without any documents permission."""
    owner, person = await library.person(), await library.person()
    shelf_id = shelves.shelf(readers=(person,))
    internal = await linked(library, shelf_id, owner)
    confidential = await linked(library, shelf_id, owner, confidentiality=CONFIDENTIAL)
    caller = library.caller(person)

    page = await client.get(f"{DOCUMENTS}/{internal}", headers=caller.headers)
    assert page.status_code == 200, page.text
    assert (page.json()["can_update"], page.json()["can_delete"]) == (False, False)
    versions = await client.get(f"{DOCUMENTS}/{internal}/versions", headers=caller.headers)
    assert versions.status_code == 200
    file_url = f"/api/v1/files/{page.json()['file']['id']}/download-url"
    assert (await client.get(file_url, headers=caller.headers)).status_code == 200

    closed = await client.get(f"{DOCUMENTS}/{confidential}", headers=caller.headers)
    assert error_code(closed) == (404, "not_found")
    change = await client.patch(
        f"{DOCUMENTS}/{internal}", json={"version": 1, "title": "Renamed"}, headers=caller.headers
    )
    assert error_code(change) == (403, "permission_denied")


async def test_a_record_of_a_module_that_is_off_opens_no_document(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, library: Library
) -> None:
    shelves = Shelves(on=False)
    owner, person = await library.person(), await library.person()
    shelf_id = shelves.shelf(changers=(person,))
    document_id = await linked(library, shelf_id, owner)
    caller = library.caller(person)
    async with module_client(
        settings, db_session, grants, *MODULES, extend=shelves.register
    ) as client:
        params = {"record_type": SHELF, "record_id": str(shelf_id)}
        listing = await client.get(LINKS, params=params, headers=caller.headers)
        assert error_code(listing) == (404, "not_found")
        page = await client.get(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
        assert error_code(page) == (404, "not_found")
        mine = await library.document(person)
        response = await client.post(LINKS, json=body(mine, shelf_id), headers=caller.headers)
        assert field_errors(response) == {("record_type", "invalid_reference")}


async def test_linking_a_document_that_the_caller_reads(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    owner, person = await library.person(), await library.person()
    shelf_id = shelves.shelf(changers=(person,))
    document_id = await library.document(owner)
    caller = library.caller(person, VIEW)

    response = await client.post(LINKS, json=body(document_id, shelf_id), headers=caller.headers)
    assert response.status_code == 201, response.text
    created = response.json()
    assert (created["record_type"], created["record_id"]) == (SHELF, str(shelf_id))
    assert created["document"]["id"] == str(document_id)
    assert created["created_by"]["id"] == str(person.user_id)
    assert shelves.locked == [shelf_id]
    assert await shown(client, caller, shelf_id) == [document_id]

    again = await client.post(LINKS, json=body(document_id, shelf_id), headers=caller.headers)
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("document_id", "not_unique")}


async def test_linking_needs_a_record_the_caller_may_change_and_a_document_they_read(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    owner, person = await library.person(), await library.person()
    looked_at, looked_after = shelves.shelf(readers=(person,)), shelves.shelf(changers=(person,))
    document_id = await library.document(owner)
    caller = library.caller(person, VIEW)

    async def refused(payload: dict[str, str]) -> httpx.Response:
        response = await client.post(LINKS, json=payload, headers=caller.headers)
        assert response.status_code in {403, 422}, response.text
        return response

    assert error_code(await refused(body(document_id, looked_at))) == (403, "permission_denied")
    unseen = await refused(body(document_id, shelves.shelf(readers=(owner,))))
    assert field_errors(unseen) == {("record_id", "invalid_reference")}
    unknown = await refused(body(document_id, looked_after) | {"record_type": "tests.box"})
    assert field_errors(unknown) == {("record_type", "invalid_reference")}
    # Read through another record, not in the library: it isn't the caller's to pass on.
    passer = await library.person()
    seen_on, kept_by = shelves.shelf(readers=(passer,)), shelves.shelf(changers=(passer,))
    other = await linked(library, seen_on, owner)
    passing = library.caller(passer)
    response = await client.post(LINKS, json=body(other, kept_by), headers=passing.headers)
    assert field_errors(response) == {("document_id", "invalid_reference")}
    assert await shown(client, caller, looked_after) == []


async def test_unlinking_leaves_the_document_in_the_library(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    owner, keeper, looker = [await library.person() for _ in range(3)]
    shelf_id = shelves.shelf(readers=(looker,), changers=(keeper,))
    session, organization_id = library.session, library.organization_id
    internal = await library.document(owner)
    internal_link = await link(session, organization_id, internal, shelf_id)
    confidential = await library.document(owner, confidentiality=CONFIDENTIAL)
    hidden_link = await link(session, organization_id, confidential, shelf_id)
    looking, keeping = library.caller(looker), library.caller(keeper)

    refused = await client.delete(f"{LINKS}/{internal_link}", headers=looking.headers)
    assert error_code(refused) == (403, "permission_denied")
    for unknown in (hidden_link, uuid.uuid7()):
        response = await client.delete(f"{LINKS}/{unknown}", headers=keeping.headers)
        assert error_code(response) == (404, "not_found")

    response = await client.delete(f"{LINKS}/{internal_link}", headers=keeping.headers)
    assert response.status_code == 204, response.text
    assert await shown(client, keeping, shelf_id) == []
    assert await has_documents(session, organization_id, SHELF, shelf_id)  # The hidden one.
    assert await session.get(Document, internal) is not None


async def test_a_new_document_can_start_on_a_record(
    client: httpx.AsyncClient, library: Library, shelves: Shelves
) -> None:
    person = await library.person()
    looked_after, looked_at = shelves.shelf(changers=(person,)), shelves.shelf(readers=(person,))
    caller = library.caller(person, VIEW, CREATE)

    async def create(record_id: uuid.UUID) -> httpx.Response:
        payload = {
            "title": "Synthetic offer",
            "file_id": str(await library.upload(person)),
            "link": {"record_type": SHELF, "record_id": str(record_id)},
        }
        return await client.post(DOCUMENTS, json=payload, headers=caller.headers)

    response = await create(looked_after)
    assert response.status_code == 201, response.text
    assert await shown(client, caller, looked_after) == [uuid.UUID(response.json()["id"])]

    count = select(func.count()).select_from(Document)
    before = (await library.session.execute(count)).scalar_one()
    assert error_code(await create(looked_at)) == (403, "permission_denied")
    unseen = await create(uuid.uuid7())
    assert field_errors(unseen) == {("link.record_id", "invalid_reference")}
    assert (await library.session.execute(count)).scalar_one() == before


@pytest.mark.parametrize("by_api", [True, False])
async def test_a_deleted_document_leaves_its_records(
    client: httpx.AsyncClient, library: Library, shelves: Shelves, by_api: bool
) -> None:
    owner = await library.person()
    shelf_id = shelves.shelf(readers=(owner,))
    document_id = await linked(library, shelf_id, owner)
    session, organization_id = library.session, library.organization_id
    assert await has_documents(session, organization_id, SHELF, shelf_id)
    assert not await has_documents(session, organization_id, SHELF, uuid.uuid7())
    if by_api:
        caller = library.caller(owner, VIEW, DELETE)
        response = await client.delete(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
        assert response.status_code == 204, response.text
    else:
        await session.delete(await session.get_one(Document, document_id))
        await session.commit()
    assert not await has_documents(session, organization_id, SHELF, shelf_id)
