"""Creating, changing, listing, and deleting documents (D-092)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.enums import Confidentiality, DocumentStatus
from app.modules.documents.models import DocumentVersion
from app.modules.documents.permissions import CREATE, DELETE, UPDATE, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library, reach_of
from app.shared.models.files import FileStatus
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

TITLE = {"title": "Synthetic handbook"}


async def create(client: httpx.AsyncClient, caller: Caller, **body: Any) -> httpx.Response:
    return await client.post(DOCUMENTS, headers=caller.headers, json=TITLE | body)


async def change(
    client: httpx.AsyncClient, caller: Caller, document_id: uuid.UUID, **body: Any
) -> httpx.Response:
    return await client.patch(
        f"{DOCUMENTS}/{document_id}", headers=caller.headers, json={"version": 1} | body
    )


async def test_a_new_document_is_the_callers_numbered_draft(
    client: httpx.AsyncClient, library: Library
) -> None:
    author = await library.person()
    caller = library.caller(author, VIEW, CREATE, UPDATE)
    category_id = await library.category(code="manuals")
    folder_id = await library.folder("Manuals")
    body = {
        "file_id": str(await library.upload(author)),
        "folder_id": str(folder_id),
        "category_id": str(category_id),
        "tags": [" Safety ", "safety", "2026"],
        "expires_on": "2027-06-30",
    }
    response = await create(client, caller, **body)
    assert response.status_code == 201, response.text
    document = response.json()
    year = datetime.now(UTC).year
    assert document["number"] == f"DOC-{year}-00001"
    assert (document["status"], document["confidentiality"]) == ("draft", "internal")
    assert document["owner"]["id"] == str(author.user_id)
    assert document["tags"] == ["safety", "2026"]
    assert document["category"]["code"] == "manuals"
    assert document["folder"]["name"] == "Manuals"
    assert document["remind_days_before"] == 30
    assert (document["current_version_no"], document["file"]["id"]) == (1, body["file_id"])
    assert (document["can_update"], document["can_delete"]) == (True, False)
    assert document["retention_policy"] is document["retained_until"] is document["approval"]
    second = await create(client, caller, file_id=str(await library.upload(author)))
    assert second.json()["number"] == f"DOC-{year}-00002"


@pytest.mark.parametrize(
    "file",
    [
        {"purpose": "approvals.attachment"},
        {"status": FileStatus.UPLOADING, "sha256": None},
        {"status": FileStatus.RELEASED},
        {"entity_type": "documents.document", "entity_id": uuid.uuid7()},
    ],
    ids=["another purpose", "not inspected", "released", "another record's"],
)
async def test_the_file_must_be_free_and_meant_for_a_document(
    client: httpx.AsyncClient, library: Library, file: dict[str, Any]
) -> None:
    author = await library.person()
    caller = library.caller(author, VIEW, CREATE)
    file_id = await library.upload(author, **file)
    await library.session.commit()
    response = await create(client, caller, file_id=str(file_id))
    assert field_errors(response) == {("file_id", "invalid_reference")}


async def test_the_file_must_be_the_callers(client: httpx.AsyncClient, library: Library) -> None:
    caller = library.caller(await library.person(), VIEW, CREATE)
    file_id = await library.upload(await library.person())
    await library.session.commit()
    response = await create(client, caller, file_id=str(file_id))
    assert field_errors(response) == {("file_id", "invalid_reference")}


async def test_refuses_a_hidden_folder_and_a_category_out_of_use(
    client: httpx.AsyncClient, library: Library
) -> None:
    author = await library.person()
    caller = library.caller(author, VIEW, CREATE)
    file_id = str(await library.upload(author))
    hidden = await library.folder(level=Confidentiality.CONFIDENTIAL)
    unused = await library.category(active=False)
    response = await create(client, caller, file_id=file_id, folder_id=str(hidden))
    assert field_errors(response) == {("folder_id", "invalid_reference")}
    response = await create(client, caller, file_id=file_id, category_id=str(unused))
    assert field_errors(response) == {("category_id", "inactive_reference")}


async def test_a_new_document_is_kept_under_its_categorys_policy(
    client: httpx.AsyncClient, library: Library
) -> None:
    author = await library.person()
    caller = library.caller(author, VIEW, CREATE)
    policy_id = await library.policy(days=10, code="ten_days")
    category_id = await library.category(retention_policy_id=policy_id)
    response = await create(
        client, caller, file_id=str(await library.upload(author)), category_id=str(category_id)
    )
    document = response.json()
    assert document["retention_policy"]["code"] == "ten_days"
    until = datetime.fromisoformat(document["retained_until"])
    assert until == datetime.fromisoformat(document["created_at"]) + timedelta(days=10)


async def test_a_policy_out_of_use_is_not_given_to_new_documents(
    client: httpx.AsyncClient, library: Library
) -> None:
    author = await library.person()
    caller = library.caller(author, VIEW, CREATE)
    policy_id = await library.policy(active=False)
    category_id = await library.category(retention_policy_id=policy_id)
    response = await create(
        client, caller, file_id=str(await library.upload(author)), category_id=str(category_id)
    )
    assert response.json()["retention_policy"] is None


async def test_a_new_category_gives_its_policy_only_to_a_document_without_one(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    chosen, offered = await library.policy(code="chosen"), await library.policy(code="offered")
    category_id = await library.category(retention_policy_id=offered)
    free = await library.document(owner)
    kept = await library.document(owner, retention_policy_id=chosen)
    codes = [
        (await change(client, caller, document_id, category_id=str(category_id))).json()[
            "retention_policy"
        ]["code"]
        for document_id in (free, kept)
    ]
    assert codes == ["offered", "chosen"]


async def test_changes_and_clears_what_it_says(client: httpx.AsyncClient, library: Library) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id = await library.document(
        owner, description="Old", expires_on=date(2027, 1, 1), tags=["old"]
    )
    response = await change(
        client, caller, document_id, title="New", description=None, expires_on=None, tags=[]
    )
    assert response.status_code == 200, response.text
    document = response.json()
    assert (document["title"], document["description"], document["expires_on"]) == (
        "New",
        None,
        None,
    )
    assert (document["tags"], document["version"]) == ([], 2)
    stale = await change(client, caller, document_id, title="Newer")
    assert error_code(stale) == (409, "version_conflict")
    for field in ("title", "owner_user_id", "confidentiality"):
        refused = await change(client, caller, document_id, version=2, **{field: None})
        assert field_errors(refused) == {(field, "required")}


@pytest.mark.parametrize("status", [DocumentStatus.IN_REVIEW, DocumentStatus.ARCHIVED])
async def test_a_document_in_review_or_archived_does_not_change(
    client: httpx.AsyncClient, library: Library, status: DocumentStatus
) -> None:
    owner = await library.person()
    document_id = await library.document(owner, status=status)
    response = await change(client, library.caller(owner, VIEW, UPDATE), document_id, title="New")
    assert error_code(response) == (409, "documents.not_editable")


async def test_a_document_is_given_only_to_a_member_in_reach(
    client: httpx.AsyncClient, library: Library, elsewhere: Library
) -> None:
    owner, colleague, outsider = [await library.person() for _ in range(3)]
    gone = await library.person(status="suspended")
    stranger = await elsewhere.person()
    caller = library.caller(owner, VIEW)
    library.grants.grant(
        caller.user_id,
        library.organization_id,
        UPDATE,
        scope=DataScope.TEAM,
        reach=reach_of(owner, colleague, gone, stranger),
    )
    document_id = await library.document(owner)
    for person in (outsider, gone, stranger):
        response = await change(client, caller, document_id, owner_user_id=str(person.user_id))
        assert field_errors(response) == {("owner_user_id", "invalid_reference")}
    response = await change(client, caller, document_id, owner_user_id=str(colleague.user_id))
    assert response.json()["owner"]["id"] == str(colleague.user_id)


async def test_lists_filter_by_tag_folder_and_search(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW)
    folder_id = await library.folder()
    tagged = await library.document(owner, tags=["safety", "site"], title="Alpha")
    filed = await library.document(owner, folder_id=folder_id, tags=["site"], title="Beta")
    loose = await library.document(owner, title="Gamma")
    cases: list[tuple[dict[str, str], list[uuid.UUID]]] = [
        ({"tag": "safety"}, [tagged]),
        ({"tag": "site"}, [tagged, filed]),
        ({"folder_id": str(folder_id)}, [filed]),
        ({"folder_id__isnull": "true"}, [tagged, loose]),
        ({"q": "gam"}, [loose]),
        ({"sort": "-title"}, [loose, filed, tagged]),
    ]
    for params, expected in cases:
        response = await client.get(DOCUMENTS, headers=caller.headers, params=params)
        assert [item["id"] for item in response.json()["items"]] == [str(i) for i in expected]


async def test_deleting_takes_every_version_and_gives_up_their_files(
    client: httpx.AsyncClient, library: Library, db_session: AsyncSession
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, DELETE)
    document_id = await library.document(owner)
    file_id = await library.version(document_id, owner)
    await library.session.commit()
    response = await client.delete(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    assert response.status_code == 204, response.text
    assert not await library.exists(document_id)
    versions = select(DocumentVersion.id).where(DocumentVersion.document_id == document_id)
    assert (await db_session.execute(versions)).first() is None
    file = await library.file(file_id)
    assert (file.status, file.entity_id) == (FileStatus.RELEASED, None)


@pytest.mark.parametrize("status", [DocumentStatus.IN_REVIEW, DocumentStatus.RETURNED])
async def test_a_document_in_approval_is_not_deleted(
    client: httpx.AsyncClient, library: Library, status: DocumentStatus
) -> None:
    owner = await library.person()
    document_id = await library.document(owner, status=status)
    response = await client.delete(
        f"{DOCUMENTS}/{document_id}", headers=library.caller(owner, VIEW, DELETE).headers
    )
    assert error_code(response) == (409, "documents.not_editable")


async def test_a_retained_document_is_deleted_only_once_its_period_ends(
    client: httpx.AsyncClient, library: Library, db_session: AsyncSession
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, DELETE)
    document_id = await library.document(owner, retention_policy_id=await library.policy(days=30))
    refused = await client.delete(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    assert error_code(refused) == (409, "documents.retained")
    uploaded = datetime.now(UTC) - timedelta(days=30, seconds=1)
    await db_session.execute(
        update(DocumentVersion)
        .where(DocumentVersion.document_id == document_id)
        .values(created_at=uploaded)
    )
    await db_session.commit()
    deleted = await client.delete(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
    assert deleted.status_code == 204, deleted.text
