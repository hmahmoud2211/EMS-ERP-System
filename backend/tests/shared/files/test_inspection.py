"""The content decides what a file is, and images lose their metadata (SECURITY §11, D-092)."""

import hashlib
import io
from dataclasses import dataclass

import pytest
from PIL import Image

from app.shared.models.files import Rejection
from app.shared.services.files import inspection
from app.shared.services.files.inspection import RejectedFileError
from app.shared.services.files.kinds import ALL_KINDS, FileKind
from tests.support import files

KINDS = {kind.extensions[0]: kind for kind in ALL_KINDS}
GENUINE = {
    "jpg": files.photo("JPEG"),
    "png": files.image("PNG"),
    "webp": files.photo("WEBP"),
    "pdf": files.PDF_BYTES,
    "docx": files.office(files.DOCX),
    "xlsx": files.office(files.XLSX),
    "pptx": files.office(files.PPTX),
    "txt": "ملاحظات تجريبية\n".encode(),
    "csv": "صمام;3\r\n".encode("cp1256"),  # As Arabic Excel saves it.
    "dwg": files.DWG_BYTES,
    "dxf": files.DXF_BYTES,
}


@dataclass(frozen=True)
class Kept:
    content: bytes
    size_bytes: int
    sha256: str

    def picture(self) -> Image.Image:
        return Image.open(io.BytesIO(self.content))


def _inspect(content: bytes, kind: FileKind) -> Kept:
    found = inspection.inspect(io.BytesIO(content), kind)
    with found.content:
        return Kept(found.content.read(), found.size_bytes, found.sha256)


def _refusal(content: bytes, kind: FileKind) -> Rejection:
    with pytest.raises(RejectedFileError) as raised:
        _inspect(content, kind)
    return raised.value.reason


@pytest.mark.parametrize("name", [name for name in GENUINE if name not in {"jpg", "png", "webp"}])
def test_keeps_a_genuine_file_as_it_is(name: str) -> None:
    found = _inspect(GENUINE[name], KINDS[name])
    assert found.content == GENUINE[name]
    assert found.size_bytes == len(GENUINE[name])
    assert found.sha256 == hashlib.sha256(GENUINE[name]).hexdigest()


@pytest.mark.parametrize("claimed", GENUINE)
@pytest.mark.parametrize("actual", GENUINE)
def test_refuses_a_file_of_another_type(actual: str, claimed: str) -> None:
    text = {"txt", "csv", "dxf", "pdf"}  # Plain text can be any text, and this PDF has no binary.
    if actual == claimed or (claimed in {"txt", "csv"} and actual in text):
        return
    assert _refusal(GENUINE[actual], KINDS[claimed]) is Rejection.TYPE


@pytest.mark.parametrize("image_format", ["JPEG", "WEBP"])
def test_an_image_loses_where_and_with_what_it_was_taken(image_format: str) -> None:
    sent = files.photo(image_format)
    assert files.CAMERA.encode() in sent
    found = _inspect(sent, KINDS["jpg" if image_format == "JPEG" else "webp"])
    assert files.CAMERA.encode() not in found.content
    with found.picture() as picture:
        assert picture.format == image_format
        assert picture.size == (4, 2)
        assert not picture.getexif()
        assert "exif" not in picture.info
    assert found.size_bytes == len(found.content)
    assert found.sha256 == hashlib.sha256(found.content).hexdigest()


def test_a_photo_taken_sideways_is_stored_upright() -> None:
    with _inspect(files.photo(orientation=6), KINDS["jpg"]).picture() as picture:
        assert picture.size == (2, 4)


def test_what_is_hidden_behind_an_image_is_dropped() -> None:
    hidden = b"<script>synthetic</script>"
    assert hidden not in _inspect(GENUINE["png"] + hidden, KINDS["png"]).content


@pytest.mark.parametrize("mode", ["P", "L", "LA", "RGBA", "1", "I;16"])
def test_every_kind_of_png_survives(mode: str) -> None:
    with _inspect(files.image(mode=mode), KINDS["png"]).picture() as picture:
        assert (picture.mode, picture.size) == (mode, (4, 2))


def test_a_palette_image_keeps_its_colours() -> None:
    sent = Image.new("RGB", (4, 2), (10, 120, 200)).convert("P", palette=Image.Palette.ADAPTIVE)
    content = io.BytesIO()
    sent.save(content, format="PNG")
    with _inspect(content.getvalue(), KINDS["png"]).picture() as picture:
        assert picture.convert("RGB").getpixel((0, 0)) == (10, 120, 200)


def test_a_transparent_colour_stays_transparent() -> None:
    content = io.BytesIO()
    Image.new("P", (4, 2), 0).save(content, format="PNG", transparency=0)
    with _inspect(content.getvalue(), KINDS["png"]).picture() as picture:
        assert picture.convert("RGBA").getpixel((0, 0))[3] == 0  # type: ignore[index]


def test_refuses_an_image_that_cannot_be_read() -> None:
    assert _refusal(GENUINE["png"][:40], KINDS["png"]) is Rejection.IMAGE


def test_refuses_an_image_with_too_many_pixels(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(inspection, "MAX_PIXELS", 8)
    assert _inspect(files.image(size=(4, 2)), KINDS["png"])
    assert _refusal(files.image(size=(3, 3)), KINDS["png"]) is Rejection.IMAGE


@pytest.mark.parametrize("part", ["word/vbaProject.bin", "word/VBAPROJECT.BIN"])
def test_refuses_macros(part: str) -> None:
    assert _refusal(files.office(files.DOCX, part), KINDS["docx"]) is Rejection.MACROS


def test_refuses_an_archive_that_is_no_office_file() -> None:
    for content in (
        files.office(files.DOCX, main="readme.txt"),
        files.office(files.XLSX),
        b"PK\x03\x04 but not an archive",
    ):
        assert _refusal(content, KINDS["docx"]) is Rejection.TYPE


def test_refuses_an_archive_with_too_many_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(inspection, "MAX_ZIP_ENTRIES", 3)
    assert _inspect(files.office(files.DOCX, "one"), KINDS["docx"])
    assert _refusal(files.office(files.DOCX, "one", "two"), KINDS["docx"]) is Rejection.TYPE


@pytest.mark.parametrize(
    "content",
    [
        b"<!DOCTYPE html><p>synthetic</p>",
        b"\xef\xbb\xbf  <HTML>",
        b"<svg xmlns='http://www.w3.org/2000/svg'/>",
        b"<script>1</script>",
        b"<?xml version='1.0'?>",
        b"#!/bin/sh\n",
        b"text, then \x00 a zero",
        b"a" * 5000 + b"\x07",
    ],
    ids=["html", "html-bom", "svg", "script", "xml", "shebang", "binary", "binary-later"],
)
@pytest.mark.parametrize("name", ["txt", "csv"])
def test_refuses_active_or_binary_content_as_text(content: bytes, name: str) -> None:
    assert _refusal(content, KINDS[name]) is Rejection.TYPE


@pytest.mark.parametrize(
    "content",
    [
        b"999\r\nmade by a synthetic tool\r\n" + files.DXF_BYTES,
        b"\xef\xbb\xbf" + files.DXF_BYTES,
        b"AutoCAD Binary DXF\r\n\x1a\x00" + bytes(16),
        files.DXF_BYTES.replace(b"\r\n", b"\n"),
    ],
    ids=["comment-first", "bom", "binary", "unix-lines"],
)
def test_accepts_the_ways_a_dxf_can_start(content: bytes) -> None:
    assert _inspect(content, KINDS["dxf"]).size_bytes == len(content)
