"""Synthetic files, their rows, and a bucket of their own in the real MinIO (D-092)."""

import io
import uuid
import zipfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, Final

from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage, StorageUnavailableError
from app.shared.models.files import FileStatus, StoredFile

JPEG: Final = "image/jpeg"
PNG: Final = "image/png"
WEBP: Final = "image/webp"
PDF: Final = "application/pdf"
DOCX: Final = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX: Final = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PPTX: Final = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
DWG: Final = "image/vnd.dwg"
DXF: Final = "image/vnd.dxf"

PDF_BYTES: Final = b"%PDF-1.7\n% Synthetic document, test data only.\n%%EOF\n"
DWG_BYTES: Final = b"AC1032" + bytes(64)
DXF_BYTES: Final = b"  0\r\nSECTION\r\n  2\r\nHEADER\r\n  0\r\nENDSEC\r\n  0\r\nEOF\r\n"

_MAIN_PARTS: Final = {
    DOCX: "word/document.xml",
    XLSX: "xl/workbook.xml",
    PPTX: "ppt/presentation.xml",
}
_GPS_IFD: Final = 0x8825
_ORIENTATION: Final = 0x0112
_MAKER: Final = 0x010F
CAMERA: Final = "Synthetic Camera"


def image(image_format: str = "PNG", size: tuple[int, int] = (4, 2), mode: str = "RGB") -> bytes:
    content = io.BytesIO()
    Image.new(mode, size, None).save(content, format=image_format)
    return content.getvalue()


def photo(image_format: str = "JPEG", orientation: int = 1) -> bytes:
    """4 by 2 pixels, with where it was taken, which camera took it, and how it was held."""
    exif = Image.Exif()
    exif[_MAKER] = CAMERA
    exif[_ORIENTATION] = orientation
    exif[_GPS_IFD] = {1: "N", 2: (30.0, 2.0, 40.0), 3: "E", 4: (31.0, 14.0, 9.0)}
    content = io.BytesIO()
    Image.new("RGB", (4, 2), "teal").save(content, format=image_format, exif=exif)
    return content.getvalue()


def office(content_type: str, *extra: str, main: str | None = None) -> bytes:
    """An Office file with its main part, and the `extra` entries."""
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        for name in ("[Content_Types].xml", main or _MAIN_PARTS[content_type], *extra):
            archive.writestr(name, "<synthetic/>")
    return content.getvalue()


async def stored_file(
    session: AsyncSession, organization_id: uuid.UUID, uploaded_by_id: uuid.UUID, **values: Any
) -> uuid.UUID:
    """The row of an inspected PDF, without bytes, in no record yet. `purpose` is needed."""
    defaults: dict[str, Any] = {
        "id": uuid.uuid7(),
        "file_name": "Synthetic.pdf",
        "content_type": PDF,
        "size_bytes": 54,
        "sha256": "0" * 64,
        "status": FileStatus.AVAILABLE,
        "completed_at": datetime.now(UTC),
    }
    file = StoredFile(
        organization_id=organization_id,
        uploaded_by_id=uploaded_by_id,
        **(defaults | values),
    )
    session.add(file)
    await session.flush()
    return file.id


async def keys_in(storage: ObjectStorage) -> set[str]:
    listed = await storage._call(
        lambda client: client.list_objects_v2(Bucket=storage.bucket).get("Contents", [])
    )
    return {item["Key"] for item in listed}


@asynccontextmanager
async def temporary_bucket(storage: ObjectStorage) -> AsyncIterator[ObjectStorage]:
    """Creates the bucket, and removes it with everything in it."""
    try:
        await storage.create_bucket()
    except StorageUnavailableError as error:
        msg = "File tests need MinIO: `docker compose up -d`, and STORAGE_* in .env (TESTING.md)"
        raise RuntimeError(msg) from error
    try:
        yield storage
    finally:
        await storage.delete(*await keys_in(storage))
        await storage._call(lambda client: client.delete_bucket(Bucket=storage.bucket))
