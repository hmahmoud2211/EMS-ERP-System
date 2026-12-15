"""What an uploaded file really is (SECURITY §11, D-092).

The content decides, never the name or the declared type: the first bytes must match the declared
type, an Office file must be what it says and carry no macros, and an image is decoded and encoded
again, which drops its metadata, such as where a photo was taken, and anything hidden behind it.
"""

import hashlib
import re
import zipfile
from dataclasses import dataclass
from tempfile import SpooledTemporaryFile
from typing import IO, Final

from PIL import Image, ImageOps, UnidentifiedImageError

from app.shared.models.files import Rejection
from app.shared.services.files.kinds import (
    DOCX,
    DWG,
    DXF,
    IMAGES,
    JPEG,
    OFFICE_FILES,
    PDF,
    PNG,
    PPTX,
    TEXT_FILES,
    WEBP,
    XLSX,
    FileKind,
)

# A 48-megapixel phone photo fits; more would cost too much memory to decode.
MAX_PIXELS: Final = 50_000_000
MAX_ZIP_ENTRIES: Final = 10_000
# Kept in memory up to this size, then in a temporary file.
SPOOL_BYTES: Final = 8 * 1024 * 1024
_HEAD: Final = 4096
_CHUNK: Final = 1024 * 1024

_OFFICE_PARTS: Final = {
    DOCX: "word/document.xml",
    XLSX: "xl/workbook.xml",
    PPTX: "ppt/presentation.xml",
}
_DWG: Final = re.compile(rb"AC10\d\d")
_DXF: Final = re.compile(rb"(?:\xef\xbb\xbf)?\s*(?:999\r?\n[^\n]*\n\s*)*0\r?\n\s*SECTION\r?\n")
_DXF_BINARY: Final = b"AutoCAD Binary DXF\r\n\x1a\x00"
# Control characters that no text file has; every text encoding in use leaves them out.
_NOT_TEXT: Final = re.compile(rb"[\x00-\x08\x0e-\x1a\x1c-\x1f\x7f]")
_ACTIVE: Final = re.compile(
    rb"(?:\xef\xbb\xbf)?\s*(?:#!|<\?|<!doctype|<(?:html|head|body|script|svg|iframe)\b)",
    re.IGNORECASE,
)


class RejectedFileError(Exception):
    def __init__(self, reason: Rejection) -> None:
        super().__init__(reason.value)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Inspected:
    """The bytes to keep, at their start."""

    content: IO[bytes]
    size_bytes: int
    sha256: str


def spool() -> IO[bytes]:
    return SpooledTemporaryFile(max_size=SPOOL_BYTES)  # The caller closes it.


def inspect(content: IO[bytes], declared: FileKind) -> Inspected:
    """Raises `RejectedFileError` unless the content is of the declared type."""
    if not _matches(content, declared):
        raise RejectedFileError(Rejection.TYPE)
    if declared in OFFICE_FILES:
        _check_office(content, declared)
    kept = _reencode(content, declared) if declared in IMAGES else content
    size, digest = _measure(kept)
    return Inspected(kept, size, digest)


def _matches(content: IO[bytes], declared: FileKind) -> bool:
    content.seek(0)
    head = content.read(_HEAD)
    signatures = {
        JPEG: head.startswith(b"\xff\xd8\xff"),
        PNG: head.startswith(b"\x89PNG\r\n\x1a\n"),
        WEBP: head.startswith(b"RIFF") and head[8:12] == b"WEBP",
        PDF: head.startswith(b"%PDF-"),
        DWG: _DWG.match(head) is not None,
        DXF: head.startswith(_DXF_BINARY) or _DXF.match(head) is not None,
        **dict.fromkeys(OFFICE_FILES, head.startswith(b"PK\x03\x04")),
        **dict.fromkeys(TEXT_FILES, _is_text(content, head)),
    }
    return signatures[declared]


def _is_text(content: IO[bytes], head: bytes) -> bool:
    if _ACTIVE.match(head):
        return False
    content.seek(0)
    while chunk := content.read(_CHUNK):
        if _NOT_TEXT.search(chunk):
            return False
    return True


def _check_office(content: IO[bytes], declared: FileKind) -> None:
    """Reads the archive's list of entries only, so nothing is unpacked."""
    content.seek(0)
    try:
        with zipfile.ZipFile(content) as archive:
            names = [info.filename for info in archive.infolist()]
    except (zipfile.BadZipFile, ValueError, OSError) as error:
        raise RejectedFileError(Rejection.TYPE) from error
    if len(names) > MAX_ZIP_ENTRIES:
        raise RejectedFileError(Rejection.TYPE)
    if not {"[Content_Types].xml", _OFFICE_PARTS[declared]} <= set(names):
        raise RejectedFileError(Rejection.TYPE)
    if any(name.lower().endswith("vbaproject.bin") for name in names):
        raise RejectedFileError(Rejection.MACROS)


def _reencode(content: IO[bytes], declared: FileKind) -> IO[bytes]:
    """The first frame, turned the way the camera held it, without metadata."""
    formats = {JPEG: "JPEG", PNG: "PNG", WEBP: "WEBP"}
    options = {"quality": 90} if declared in (JPEG, WEBP) else {}
    content.seek(0)
    kept = spool()
    try:
        with Image.open(content, formats=[formats[declared]]) as image:
            clean = _upright_copy(image)
            profile = image.info.get("icc_profile")
        clean.save(kept, format=formats[declared], icc_profile=profile, **options)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as error:
        kept.close()
        raise RejectedFileError(Rejection.IMAGE) from error
    return kept


def _upright_copy(image: Image.Image) -> Image.Image:
    """The pixels only, in a new image."""
    width, height = image.size
    if width * height > MAX_PIXELS:
        msg = "Too many pixels"
        raise ValueError(msg)
    upright = ImageOps.exif_transpose(image)
    if "transparency" in upright.info and upright.mode in {"1", "L", "P", "RGB"}:
        upright = upright.convert("RGBA")
    clean = Image.new(upright.mode, upright.size)
    if upright.mode == "P":
        clean.putpalette(upright.getpalette() or [])
    clean.paste(upright)
    return clean


def _measure(content: IO[bytes]) -> tuple[int, str]:
    digest, size = hashlib.sha256(), 0
    content.seek(0)
    while chunk := content.read(_CHUNK):
        digest.update(chunk)
        size += len(chunk)
    content.seek(0)
    return size, digest.hexdigest()
