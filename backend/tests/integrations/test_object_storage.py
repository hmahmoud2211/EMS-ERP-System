"""The object storage client against the real MinIO: what it signs, storage enforces (D-092)."""

import io
import logging
import uuid
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.integrations.object_storage import (
    QUARANTINE,
    ObjectStorage,
    StorageUnavailableError,
    content_disposition,
)
from tests.support.files import PDF, PDF_BYTES, keys_in

SIZE = len(PDF_BYTES)


@pytest.fixture
def key() -> str:
    return f"{QUARANTINE}{uuid.uuid7()}"


async def _put(url: str, content: bytes, **headers: str) -> int:
    async with httpx.AsyncClient() as client:
        sent = {"Content-Type": PDF} | headers
        return (await client.put(url, content=content, headers=sent)).status_code


async def _read(storage: ObjectStorage, key: str) -> bytes:
    content = io.BytesIO()
    await storage.read(key, content)
    return content.getvalue()


async def test_an_upload_url_takes_exactly_what_it_was_signed_for(
    storage: ObjectStorage, key: str
) -> None:
    url = storage.upload_url(key, PDF, SIZE)
    assert await _put(url, PDF_BYTES + b"more") == 403
    assert await _put(url, PDF_BYTES, **{"Content-Type": "text/html"}) == 403
    assert await _put(url.replace(key, f"{key}-other"), PDF_BYTES) == 403
    assert await storage.size(key) is None
    assert await _put(url, PDF_BYTES) == 200
    assert await storage.size(key) == SIZE
    assert await _read(storage, key) == PDF_BYTES


async def test_a_download_url_always_saves_the_file_under_its_name(
    storage: ObjectStorage, key: str
) -> None:
    await storage.write(key, io.BytesIO(PDF_BYTES), PDF)
    url = storage.download_url(key, "تقرير 1.pdf", PDF)
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        assert (await client.get(url.partition("?")[0])).status_code == 403
        assert (await client.put(url, content=b"replaced")).status_code == 403
    assert (response.status_code, response.content) == (200, PDF_BYTES)
    assert response.headers["content-type"] == PDF
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-disposition"] == (
        "attachment; filename=\"_____ 1.pdf\"; filename*=UTF-8''"
        "%D8%AA%D9%82%D8%B1%D9%8A%D8%B1%201.pdf"
    )


@pytest.mark.parametrize(
    "file_name", ['a"; filename="b.exe', "a\r\nX-Injected: 1.pdf", "100%41.pdf", "a\\b.pdf"]
)
def test_a_name_cannot_break_out_of_the_header(file_name: str) -> None:
    header = content_disposition(file_name)
    plain = header.partition('filename="')[2].partition('"; filename*=')[0]
    assert not set('"\\%\r\n') & set(plain)
    assert "\r" not in header
    assert header.count('"') == 2


async def test_deleting_is_repeatable(storage: ObjectStorage, key: str) -> None:
    await storage.write(key, io.BytesIO(PDF_BYTES), PDF)
    await storage.delete(key, f"{key}-never-there")
    await storage.delete(key)
    assert key not in await keys_in(storage)


async def test_what_is_left_in_quarantine_expires(storage: ObjectStorage) -> None:
    assert await storage.create_bucket() is False  # It exists; its rule is put back.
    rules: list[Any] = await storage._call(
        lambda client: client.get_bucket_lifecycle_configuration(Bucket=storage.bucket)["Rules"]
    )
    assert [(r["Status"], r["Filter"]["Prefix"], r["Expiration"]["Days"]) for r in rules] == [
        ("Enabled", QUARANTINE, 1)
    ]


async def test_the_app_gets_the_public_endpoint_and_the_api_uses_its_own(
    settings: Settings, key: str
) -> None:
    public = settings.model_copy(
        update={"storage_public_endpoint_url": "https://files.example.test"}
    )
    storage = ObjectStorage(public)
    for url in (storage.upload_url(key, PDF, SIZE), storage.download_url(key, "a.pdf", PDF)):
        assert url.startswith(f"https://files.example.test/{storage.bucket}/{key}?")
        assert "X-Amz-Expires=300" in url
    assert await storage.size(key) is None  # Asked at the internal endpoint.


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"storage_access_key_id": None}, "not set"),
        ({"storage_endpoint_url": "http://localhost:9"}, "EndpointConnectionError"),
        ({"storage_bucket": "ems-erp-no-such-bucket"}, "NoSuchBucket"),
    ],
    ids=["unconfigured", "unreachable", "no-bucket"],
)
async def test_every_failure_is_one_error_without_the_url_or_the_key(
    changes: dict[str, Any], reason: str, settings: Settings, storage: ObjectStorage, key: str
) -> None:
    broken = ObjectStorage(settings.model_copy(update=changes))
    with pytest.raises(StorageUnavailableError, match=reason) as raised:
        await broken.write(key, io.BytesIO(PDF_BYTES), PDF)
    assert key not in str(raised.value)
    assert "localhost" not in str(raised.value)
    with pytest.raises(StorageUnavailableError):
        await broken.check()


async def test_the_credentials_never_reach_the_log(
    settings: Settings, storage: ObjectStorage, key: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await storage.write(key, io.BytesIO(PDF_BYTES), PDF)
    credentials = settings.storage_credentials
    assert credentials is not None
    assert credentials[1] not in caplog.text
    assert credentials[1] not in repr(settings)
