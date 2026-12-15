"""A document's versions and its download history (D-092)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.enums import DocumentStatus
from app.modules.documents.permissions import UPDATE, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library
from app.shared.models.files import FileDownload
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

DECIDED = datetime(2026, 12, 1, tzinfo=UTC)


async def add(
    client: httpx.AsyncClient, caller: Caller, document_id: uuid.UUID, **body: Any
) -> httpx.Response:
    return await client.post(
        f"{DOCUMENTS}/{document_id}/versions", headers=caller.headers, json={"version": 1} | body
    )


async def test_a_new_version_becomes_the_current_one(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner, editor = await library.person(), await library.person()
    caller = library.caller(editor, VIEW, UPDATE)
    document_id = await library.document(owner, retention_applied_at=DECIDED)
    file_id = await library.upload(editor, file_name="Second.pdf")
    await library.session.commit()
    response = await add(
        client, caller, document_id, file_id=str(file_id), change_note="Second issue"
    )
    assert response.status_code == 201, response.text
    document = response.json()
    assert (document["current_version_no"], document["version"]) == (2, 2)
    assert document["file"]["file_name"] == "Second.pdf"
    # Its retention period starts again.
    assert (await library.reload(document_id)).retention_applied_at is None
    listed = await client.get(f"{DOCUMENTS}/{document_id}/versions", headers=caller.headers)
    second, first = listed.json()["items"]
    assert (second["version_no"], second["change_note"]) == (2, "Second issue")
    assert second["created_by"]["id"] == str(editor.user_id)
    assert (first["version_no"], first["created_by"]["id"]) == (1, str(owner.user_id))


@pytest.mark.parametrize(
    ("status", "after"),
    [
        (DocumentStatus.DRAFT, "draft"),
        (DocumentStatus.RETURNED, "returned"),
        (DocumentStatus.APPROVED, "draft"),
        (DocumentStatus.REJECTED, "draft"),
    ],
)
async def test_a_decided_document_becomes_a_draft_again(
    client: httpx.AsyncClient, library: Library, status: DocumentStatus, after: str
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id = await library.document(owner, status=status)
    file_id = await library.upload(owner)
    await library.session.commit()
    response = await add(client, caller, document_id, file_id=str(file_id))
    assert response.json()["status"] == after


@pytest.mark.parametrize("status", [DocumentStatus.IN_REVIEW, DocumentStatus.ARCHIVED])
async def test_a_document_in_review_or_archived_takes_no_version(
    client: httpx.AsyncClient, library: Library, status: DocumentStatus
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id = await library.document(owner, status=status)
    file_id = await library.upload(owner)
    await library.session.commit()
    response = await add(client, caller, document_id, file_id=str(file_id))
    assert error_code(response) == (409, "documents.not_editable")


async def test_a_version_needs_a_file_of_its_own(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id, other_id = await library.document(owner), await library.document(owner)
    taken = await library.version(other_id, owner)
    await library.session.commit()
    response = await add(client, caller, document_id, file_id=str(taken))
    assert field_errors(response) == {("file_id", "invalid_reference")}
    assert (await library.reload(document_id)).current_version_no == 1


async def test_the_download_history_is_for_those_who_may_change_the_document(
    client: httpx.AsyncClient, library: Library, db_session: AsyncSession
) -> None:
    owner, reader = await library.person(), await library.person()
    document_id = await library.document(owner)
    file_id = await library.version(document_id, owner)
    other_file = await library.version(await library.document(owner), owner)
    now = datetime.now(UTC)
    for minutes, file, person in (
        (5, file_id, reader),
        (1, file_id, owner),
        (0, other_file, owner),
    ):
        db_session.add(
            FileDownload(
                id=uuid.uuid7(),
                organization_id=library.organization_id,
                file_id=file,
                user_id=person.user_id,
                occurred_at=now - timedelta(minutes=minutes),
            )
        )
    await db_session.commit()
    url = f"{DOCUMENTS}/{document_id}/downloads"
    response = await client.get(url, headers=library.caller(owner, VIEW, UPDATE).headers)
    items = response.json()["items"]
    assert [item["user"]["id"] for item in items] == [str(owner.user_id), str(reader.user_id)]
    assert {(item["version_no"], item["file_name"]) for item in items} == {(2, "Synthetic.pdf")}
    refused = await client.get(url, headers=library.caller(reader, VIEW).headers)
    assert error_code(refused) == (403, "permission_denied")


async def test_a_reused_key_adds_one_version(client: httpx.AsyncClient, library: Library) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id = await library.document(owner)
    file_id = await library.upload(owner)
    await library.session.commit()
    body = {"version": 1, "file_id": str(file_id)}
    headers = caller.headers | {"Idempotency-Key": str(uuid.uuid7())}
    url = f"{DOCUMENTS}/{document_id}/versions"
    first, second = [await client.post(url, headers=headers, json=body) for _ in range(2)]
    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json() == second.json()
    assert (await library.reload(document_id)).current_version_no == 2
