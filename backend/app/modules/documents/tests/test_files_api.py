"""Files over the API, with real bytes in MinIO (API_CONVENTIONS §11, D-092).

`tests/shared/files/` covers the inspection, the jobs, and the rules of the kernel's services.
"""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.approvals.models import GENERIC_REQUEST
from app.modules.approvals.tests.requests import form_schema, form_version, request_type
from app.modules.approvals.tests.support import published_workflow, user_step
from app.modules.documents.enums import Confidentiality
from app.modules.documents.permissions import CREATE, SCAN_FLAG, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library
from app.shared.models.files import FileDownload
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.files import PDF, PDF_BYTES
from tests.support.http import app_of

FILES = "/api/v1/files"
SESSIONS = f"{FILES}/upload-sessions"
UPLOAD = {
    "purpose": "documents.version",
    "file_name": "Synthetic manual.pdf",
    "content_type": PDF,
    "size_bytes": len(PDF_BYTES),
}

pytestmark = pytest.mark.usefixtures("storage")


async def start(client: httpx.AsyncClient, caller: Caller, **changes: Any) -> dict[str, Any]:
    response = await client.post(SESSIONS, headers=caller.headers, json=UPLOAD | changes)
    assert response.status_code == 201, response.text
    session: dict[str, Any] = response.json()
    return session


async def put(session: dict[str, Any], content: bytes = PDF_BYTES) -> None:
    async with httpx.AsyncClient() as storage:
        response = await storage.put(
            session["upload_url"], content=content, headers=session["required_headers"]
        )
    assert response.status_code == 200, response.text


async def complete(
    client: httpx.AsyncClient, caller: Caller, session: dict[str, Any]
) -> httpx.Response:
    return await client.post(
        f"{SESSIONS}/{session['upload_session_id']}/actions/complete", headers=caller.headers
    )


async def uploaded(client: httpx.AsyncClient, caller: Caller, **changes: Any) -> str:
    session = await start(client, caller, **changes)
    await put(session)
    response = await complete(client, caller, session)
    assert response.status_code == 200, response.text
    file_id: str = response.json()["id"]
    return file_id


async def test_from_upload_to_another_readers_download(
    client: httpx.AsyncClient, library: Library, db_session: AsyncSession
) -> None:
    author = library.caller(await library.person(), VIEW, CREATE)
    reader = library.caller(await library.person(), VIEW)
    file_id = await uploaded(client, author)
    url = f"{FILES}/{file_id}/download-url"
    # In no document yet, it is its uploader's only.
    assert error_code(await client.get(url, headers=reader.headers)) == (404, "not_found")
    created = await client.post(
        DOCUMENTS, headers=author.headers, json={"title": "Synthetic manual", "file_id": file_id}
    )
    assert created.status_code == 201, created.text
    described = await client.get(f"{FILES}/{file_id}", headers=reader.headers)
    assert described.json() | {"status": "available", "file_name": UPLOAD["file_name"]} == (
        described.json()
    )
    link = await client.get(url, headers=reader.headers)
    assert link.status_code == 200, link.text
    async with httpx.AsyncClient() as browser:
        download = await browser.get(link.json()["url"])
    assert download.content == PDF_BYTES
    assert download.headers["content-disposition"].startswith("attachment")
    statement = select(FileDownload.user_id).where(FileDownload.file_id == uuid.UUID(file_id))
    assert list((await db_session.execute(statement)).scalars()) == [reader.user_id]


async def test_an_approver_downloads_what_a_request_attaches(
    client: httpx.AsyncClient, library: Library, db_session: AsyncSession
) -> None:
    """A `file` field of a form (D-090), from the requester's upload to the approver's download."""
    organization_id, approver = library.organization_id, await library.person()
    field = {"key": "quote", "type": "file", "label_en": "Quotation", "required": True}
    version = await form_version(db_session, organization_id, form_schema(field))
    workflow_id = await published_workflow(
        db_session, organization_id, [user_step(1, approver)], entity_type=GENERIC_REQUEST
    )
    kind = await request_type(db_session, organization_id, workflow_id, version.form_definition_id)
    type_id = str(kind.id)
    await db_session.commit()
    requester = library.caller(await library.person(), "approvals.requests.create")
    file_id = await uploaded(client, requester, purpose="approvals.attachment")
    created = await client.post(
        "/api/v1/generic-requests",
        headers=requester.headers,
        json={"request_type_id": type_id, "values": {"quote": [file_id]}},
    )
    assert created.status_code == 201, created.text
    reader = library.caller(approver, "approvals.tasks.act")
    url = f"{FILES}/{file_id}/download-url"
    assert error_code(await client.get(url, headers=reader.headers)) == (404, "not_found")
    sent = await client.post(
        f"/api/v1/generic-requests/{created.json()['id']}/actions/submit",
        headers=requester.headers,
        json={"version": created.json()["version"]},
    )
    assert sent.status_code == 200, sent.text
    link = await client.get(url, headers=reader.headers)
    assert link.status_code == 200, link.text
    async with httpx.AsyncClient() as browser:
        assert (await browser.get(link.json()["url"])).content == PDF_BYTES


async def test_a_confidential_documents_file_is_closed_with_it(
    client: httpx.AsyncClient, library: Library
) -> None:
    owner = await library.person()
    reader = library.caller(await library.person(), VIEW)
    document_id = await library.document(owner, confidentiality=Confidentiality.CONFIDENTIAL)
    file_id = await library.version(document_id, owner)
    await library.session.commit()
    for path in (f"{FILES}/{file_id}", f"{FILES}/{file_id}/download-url"):
        assert error_code(await client.get(path, headers=reader.headers)) == (404, "not_found")
        own = await client.get(path, headers=library.caller(owner, VIEW).headers)
        assert own.status_code == 200, own.text


async def test_refuses_content_that_is_not_what_was_declared(
    client: httpx.AsyncClient, library: Library
) -> None:
    caller = library.caller(await library.person())
    session = await start(client, caller)
    assert error_code(await complete(client, caller, session)) == (409, "conflict")
    await put(session, b"#!" + PDF_BYTES[2:])
    response = await complete(client, caller, session)
    assert error_code(response) == (422, "file_rejected")
    assert response.json()["error"]["details"][0]["params"] == {"reason": "type"}


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"purpose": "probes.unknown"}, ("purpose", "invalid_choice")),
        ({"content_type": "text/html"}, ("content_type", "invalid_choice")),
        ({"file_name": "manual.exe"}, ("file_name", "invalid_format")),
        ({"size_bytes": 10**12}, ("size_bytes", "out_of_range")),
        ({"size_bytes": 0}, ("size_bytes", "out_of_range")),
    ],
)
async def test_refuses_what_may_not_be_uploaded(
    client: httpx.AsyncClient,
    library: Library,
    change: dict[str, Any],
    problem: tuple[str, str],
) -> None:
    caller = library.caller(await library.person())
    response = await client.post(SESSIONS, headers=caller.headers, json=UPLOAD | change)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {problem}


async def test_where_uploads_are_scanned_nobody_downloads_one_before(
    client: httpx.AsyncClient, library: Library
) -> None:
    flag = FeatureFlagDefinition(SCAN_FLAG.key, default=True)
    app_of(client).state.registry.feature_flags[flag.key] = flag
    caller = library.caller(await library.person(), VIEW, CREATE)
    file_id = await uploaded(client, caller)
    body = {"title": "Synthetic manual", "file_id": file_id}
    created = await client.post(DOCUMENTS, headers=caller.headers, json=body)
    assert created.json()["file"]["status"] == "pending_scan"
    response = await client.get(f"{FILES}/{file_id}/download-url", headers=caller.headers)
    assert error_code(response) == (409, "conflict")


async def test_another_users_session_looks_missing(
    client: httpx.AsyncClient, library: Library, storage: ObjectStorage
) -> None:
    session = await start(client, library.caller(await library.person()))
    await put(session)
    other = library.caller(await library.person())
    assert error_code(await complete(client, other, session)) == (404, "not_found")
    key = f"quarantine/{session['upload_session_id']}"
    assert await storage.size(key) == len(PDF_BYTES)
