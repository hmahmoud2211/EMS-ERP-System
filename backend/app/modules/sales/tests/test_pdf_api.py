"""A quotation's PDF over the API (D-127): kept with an approved revision, a preview before that.

The files go to the run's own bucket in MinIO, and are read back from it.
"""

import hashlib
import io
import uuid
from typing import Any, Final

import httpx
import pytest

from app.integrations.object_storage import ObjectStorage
from app.modules.access.tests.factories import AccessRecords
from app.modules.sales.models import QuotationPdf
from app.modules.sales.permissions import VIEW
from app.modules.sales.services.pdfs import RevisionReader
from app.modules.sales.tests.support import QUOTATIONS, Quoting, act, decide, reach_of
from app.shared.models.files import StoredFile
from app.shared.registries import get_registry
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.files import image, stored_file
from tests.support.http import app_of
from tests.support.pdf import fonts_in, images_in

FILES: Final = "/api/v1/files"
INTER: Final = frozenset({"Inter", "Inter-Bold"})
PLEX: Final = frozenset({"IBM-Plex-Sans-Arabic", "IBM-Plex-Sans-Arabic-Bold"})


@pytest.fixture(autouse=True)
def bucket(storage: ObjectStorage) -> ObjectStorage:
    return storage


async def make(
    client: httpx.AsyncClient, caller: Caller, quotation_id: uuid.UUID, language: str = "en"
) -> httpx.Response:
    return await client.post(
        f"{QUOTATIONS}/{quotation_id}/revisions/1/pdf",
        headers=caller.headers,
        json={"language": language},
    )


async def made(
    client: httpx.AsyncClient, caller: Caller, quotation_id: uuid.UUID, language: str = "en"
) -> dict[str, Any]:
    response = await make(client, caller, quotation_id, language)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def content_of(storage: ObjectStorage, file_id: str) -> bytes:
    content = io.BytesIO()
    await storage.read(f"files/{file_id}", content)
    return content.getvalue()


async def downloads(client: httpx.AsyncClient, caller: Caller, file_id: str) -> int:
    response = await client.get(f"{FILES}/{file_id}/download-url", headers=caller.headers)
    return response.status_code


async def test_an_approved_revision_keeps_one_pdf_in_each_language(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, storage: ObjectStorage
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "approved")
    number = (await quoting.reload(quotation_id)).number
    english = await made(client, manager, quotation_id)
    assert english | {"id": "", "created_at": ""} == {
        "id": "",
        "file_name": f"{number}-R1-en.pdf",
        "content_type": "application/pdf",
        "size_bytes": english["size_bytes"],
        "status": "available",
        "created_at": "",
    }
    assert (await made(client, manager, quotation_id))["id"] == english["id"]
    arabic = await made(client, manager, quotation_id, "ar")
    assert arabic["file_name"] == f"{number}-R1-ar.pdf"
    as_asked = await client.post(
        f"{QUOTATIONS}/{quotation_id}/revisions/1/pdf",
        headers=manager.headers | {"Accept-Language": "ar"},
        json={},
    )
    assert as_asked.json()["id"] == arabic["id"]

    revision = await quoting.current(quotation_id)
    kept = await quoting.office.all(QuotationPdf, QuotationPdf.revision_id == revision.id)
    assert {(each.language, str(each.file_id)) for each in kept} == {
        ("en", english["id"]),
        ("ar", arabic["id"]),
    }
    files = await quoting.office.all(StoredFile, StoredFile.entity_id == revision.id)
    assert {(each.entity_type, str(each.id)) for each in files} == {
        ("sales.quotation_revision", english["id"]),
        ("sales.quotation_revision", arabic["id"]),
    }
    pdf = await content_of(storage, english["id"])
    [file] = [each for each in files if str(each.id) == english["id"]]
    assert file.sha256 == hashlib.sha256(pdf).hexdigest()
    assert pdf.startswith(b"%PDF")
    assert len(pdf) == english["size_bytes"]
    assert "Inter" in fonts_in(pdf) <= {*INTER, *PLEX}
    assert "IBM-Plex-Sans-Arabic" in fonts_in(await content_of(storage, arabic["id"])) <= PLEX
    assert images_in(pdf) == 0


async def test_whoever_reads_the_quotation_downloads_its_kept_pdf(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    quotation_id = await quoting.quotation(owner, "sent")
    file_id = (await made(client, manager, quotation_id))["id"]
    reader = quoting.caller(await quoting.person(), VIEW)
    assert await downloads(client, reader, file_id) == 200
    someone = await quoting.person()
    narrow = quoting.caller(someone, VIEW, over=reach_of(someone))
    assert await downloads(client, narrow, file_id) == 404
    assert error_code(await make(client, narrow, quotation_id)) == (404, "not_found")
    owners = get_registry(app_of(client)).files.owners
    assert isinstance(owners["sales.quotation_revision"], RevisionReader)


async def test_a_draft_gives_a_new_preview_that_only_its_maker_downloads(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    number = (await quoting.reload(quotation_id)).number
    first = await made(client, manager, quotation_id, "ar")
    assert first["file_name"] == f"{number}-R1-draft-ar.pdf"
    assert (await made(client, manager, quotation_id, "ar"))["id"] != first["id"]
    [file] = await quoting.office.all(StoredFile, StoredFile.id == uuid.UUID(first["id"]))
    assert (file.entity_type, file.entity_id, file.uploaded_by_id) == (None, None, manager.user_id)
    assert await quoting.office.all(QuotationPdf) == []
    assert await downloads(client, manager, first["id"]) == 200
    reader = quoting.caller(await quoting.person(), VIEW)
    assert await downloads(client, reader, first["id"]) == 404


async def test_its_approvers_preview_it_while_they_decide(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    approver = await quoting.person()
    await quoting.approved_by(approver)
    quotation_id = await quoting.quotation(await quoting.person())
    caller = quoting.caller(approver)
    assert error_code(await make(client, caller, quotation_id)) == (404, "not_found")
    await act(client, quoting, manager, quotation_id, "submit")
    preview = await made(client, caller, quotation_id)
    assert "-draft-" in preview["file_name"]
    await decide(client, quoting, approver, "approve")
    assert error_code(await make(client, caller, quotation_id)) == (404, "not_found")


async def test_a_revision_it_does_not_have_or_a_language_it_does_not_speak(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    missing = await client.post(
        f"{QUOTATIONS}/{quotation_id}/revisions/2/pdf",
        headers=manager.headers,
        json={"language": "en"},
    )
    assert error_code(missing) == (404, "not_found")
    french = await make(client, manager, quotation_id, "fr")
    assert error_code(french) == (422, "validation_error")
    assert field_errors(french) == {("language", "invalid_choice")}


async def test_the_organizations_logo_is_on_it(
    client: httpx.AsyncClient,
    quoting: Quoting,
    manager: Caller,
    storage: ObjectStorage,
    grants: GrantTable,
    org_a: AccessRecords,
) -> None:
    logo = image("PNG", (40, 20))
    designer = Caller(org_a.user_id, org_a.organization_id)
    grants.grant(designer.user_id, org_a.organization_id, "settings.branding.manage")
    file_id = await stored_file(
        quoting.session,
        org_a.organization_id,
        designer.user_id,
        purpose="settings.logo",
        file_name="logo.png",
        content_type="image/png",
        size_bytes=len(logo),
    )
    await storage.write(f"files/{file_id}", io.BytesIO(logo), "image/png")
    placed = await client.put(
        "/api/v1/branding/logo", headers=designer.headers, json={"file_id": str(file_id)}
    )
    assert placed.status_code == 200, placed.text
    quotation_id = await quoting.quotation(await quoting.person(), "approved")
    pdf = await content_of(storage, (await made(client, manager, quotation_id))["id"])
    assert images_in(pdf) == 1
