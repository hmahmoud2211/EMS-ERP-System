"""Who reads which documents and folders (PERMISSIONS §3, D-092)."""

import uuid

import httpx
import pytest

from app.modules.documents.enums import Confidentiality
from app.modules.documents.permissions import CONFIDENTIAL_VIEW, RESTRICTED_VIEW, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library, reach_of
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code

INTERNAL, CONFIDENTIAL, RESTRICTED = Confidentiality
FOLDERS = "/api/v1/document-folders"


async def listed(client: httpx.AsyncClient, caller: Caller, url: str = DOCUMENTS) -> set[uuid.UUID]:
    response = await client.get(url, headers=caller.headers)
    assert response.status_code == 200, response.text
    return {uuid.UUID(item["id"]) for item in response.json()["items"]}


async def reads(client: httpx.AsyncClient, caller: Caller, document_id: uuid.UUID) -> bool:
    """One document's page, its versions, and its place in the list always agree."""
    page = await client.get(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    versions = await client.get(f"{DOCUMENTS}/{document_id}/versions", headers=caller.headers)
    assert page.status_code in {200, 404}
    assert versions.status_code == page.status_code
    assert (document_id in await listed(client, caller)) is (page.status_code == 200)
    return page.status_code == 200


@pytest.mark.parametrize(
    ("codes", "levels"),
    [
        ([VIEW], {INTERNAL}),
        ([VIEW, CONFIDENTIAL_VIEW], {INTERNAL, CONFIDENTIAL}),
        ([VIEW, RESTRICTED_VIEW], {INTERNAL, CONFIDENTIAL, RESTRICTED}),
    ],
)
async def test_each_level_needs_its_permission(
    client: httpx.AsyncClient, library: Library, codes: list[str], levels: set[Confidentiality]
) -> None:
    owner = await library.person()
    caller = library.caller(await library.person(), *codes)
    for level in Confidentiality:
        document_id = await library.document(owner, confidentiality=level)
        assert await reads(client, caller, document_id) is (level in levels), level


@pytest.mark.parametrize("level", list(Confidentiality))
async def test_a_documents_folder_closes_it_too(
    client: httpx.AsyncClient, library: Library, level: Confidentiality
) -> None:
    owner = await library.person()
    caller = library.caller(await library.person(), VIEW)
    folder_id = await library.folder(level=level)
    document_id = await library.document(owner, folder_id=folder_id)
    assert await reads(client, caller, document_id) is (level is INTERNAL)


async def test_everyone_reads_their_own_whatever_its_level_and_folder(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW)
    folder_id = await library.folder(level=RESTRICTED)
    document_id = await library.document(owner, confidentiality=RESTRICTED, folder_id=folder_id)
    assert await reads(client, caller, document_id)
    response = await client.get(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    # Which folder it is in is the folder's secret, not the document's.
    assert response.json()["folder"] is None
    assert response.json()["effective_confidentiality"] == "restricted"


async def test_without_documents_view_nothing_is_readable(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(owner, RESTRICTED_VIEW)
    document_id = await library.document(owner)
    response = await client.get(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    assert error_code(response) == (404, "not_found")
    response = await client.get(DOCUMENTS, headers=caller.headers)
    assert error_code(response) == (403, "permission_denied")


async def test_a_scope_is_matched_against_the_owner(
    client: httpx.AsyncClient, library: Library
) -> None:
    """Each level has its own scope: here a department's confidential documents, and every
    internal one."""
    mine, other = await library.person(), await library.person()
    caller = library.caller(await library.person(), VIEW)
    library.grants.grant(
        caller.user_id,
        library.organization_id,
        CONFIDENTIAL_VIEW,
        scope=DataScope.DEPARTMENT,
        reach=reach_of(mine),
    )
    assert await reads(client, caller, await library.document(mine, confidentiality=CONFIDENTIAL))
    assert await reads(client, caller, await library.document(other))
    hidden = await library.document(other, confidentiality=CONFIDENTIAL)
    assert not await reads(client, caller, hidden)


async def test_a_scope_reaches_the_documents_of_the_people_placed_in_it(
    client: httpx.AsyncClient, library: Library
) -> None:
    """A department's grant names no people: their employee records place them there."""
    department = await library.staff.department()
    inside = await library.person(department_id=department)
    outside = await library.person()
    caller = library.caller(await library.person())
    reach = await library.department_reach(department)
    library.grants.grant(
        caller.user_id, library.organization_id, VIEW, scope=DataScope.DEPARTMENT, reach=reach
    )
    assert await reads(client, caller, await library.document(inside))
    assert not await reads(client, caller, await library.document(outside))


async def test_a_confidential_level_needs_the_view_to_reach_the_owner(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(await library.person(), RESTRICTED_VIEW)
    library.grants.grant(caller.user_id, library.organization_id, VIEW, scope=DataScope.OWN)
    document_id = await library.document(owner, confidentiality=RESTRICTED)
    assert not await reads(client, caller, document_id)


async def test_another_organizations_documents_look_missing(
    client: httpx.AsyncClient, library: Library, elsewhere: Library
) -> None:
    caller = library.caller(await library.person(), VIEW, RESTRICTED_VIEW)
    assert not await reads(client, caller, await elsewhere.document(await elsewhere.person()))


@pytest.mark.parametrize(
    ("codes", "levels"),
    [
        ([VIEW], {INTERNAL}),
        ([VIEW, CONFIDENTIAL_VIEW], {INTERNAL, CONFIDENTIAL}),
        ([VIEW, RESTRICTED_VIEW], {INTERNAL, CONFIDENTIAL, RESTRICTED}),
    ],
)
async def test_folders_are_seen_by_level(
    client: httpx.AsyncClient, library: Library, codes: list[str], levels: set[Confidentiality]
) -> None:
    caller = library.caller(await library.person(), *codes)
    folders = {
        level: await library.folder(f"Folder {level}", level=level) for level in Confidentiality
    }
    assert await listed(client, caller, FOLDERS) == {folders[level] for level in levels}
    for level, folder_id in folders.items():
        response = await client.get(f"{FOLDERS}/{folder_id}", headers=caller.headers)
        assert response.status_code == (200 if level in levels else 404), level
