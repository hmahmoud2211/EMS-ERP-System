"""PDFs from HTML: Arabic in the bundled fonts, and nothing fetched but them (D-127, R-006).

That WeasyPrint joins Arabic letters and lays out right to left was checked by eye on a rendered
page (D-127). These tests keep what that check depends on: the bundled fonts, never the machine's.
"""

from pathlib import Path

import pytest

from app.shared.services.pdf import engine
from app.shared.services.pdf.frame import Frame, Party, data_uri
from app.shared.services.pdf.rendering import FONT_FILES, FONTS_DIR, pdf_of
from app.shared.services.pdf.templates import Templates
from tests.support.files import image
from tests.support.pdf import fonts_in, images_in

BUNDLED = {"Inter", "Inter-Bold", "IBM-Plex-Sans-Arabic", "IBM-Plex-Sans-Arabic-Bold"}
LETTER = (
    '{% extends "frame.html" %}'
    "{% block content %}<h2>{{ title }}</h2><p>{{ body }}</p>{% endblock %}"
)


def letter(directory: Path, locale: str, **values: str | Frame) -> str:
    (directory / "letter.html").write_text(LETTER, "utf-8")
    frame = Frame("Synthetic", "SYN-1", Party("شركة الهندسة التجريبية", ("القاهرة",)))
    defaults = {"frame": frame, "title": "عرض سعر", "body": "لوحة تحكم PLC مع شاشة HMI"}
    return Templates(directory).render("letter.html", locale, **(defaults | values))


@pytest.mark.parametrize("locale", ["ar", "en"])
async def test_arabic_and_latin_text_are_set_in_the_bundled_fonts(
    tmp_path: Path, locale: str
) -> None:
    pdf = await pdf_of(letter(tmp_path, locale))
    assert pdf.startswith(b"%PDF-")
    used = fonts_in(pdf)
    assert used <= BUNDLED, used
    # Arabic text first takes Plex, which has Latin letters too; English text takes Inter.
    assert "IBM-Plex-Sans-Arabic" in used
    assert ("Inter" in used) == (locale == "en")


async def test_a_logo_written_into_the_document_is_shown(tmp_path: Path) -> None:
    issuer = Party("Synthetic Engineering Co.")
    with_logo = Frame("x", "x", issuer, logo=data_uri(image("PNG", (40, 20)), "image/png"))
    assert images_in(await pdf_of(letter(tmp_path, "en", frame=with_logo))) == 1
    assert images_in(await pdf_of(letter(tmp_path, "en", frame=Frame("x", "x", issuer)))) == 0


async def test_another_file_or_the_network_is_never_fetched(tmp_path: Path) -> None:
    (tmp_path / "other.png").write_bytes(image("PNG", (40, 20)))
    body = f'<img src="{(tmp_path / "other.png").as_uri()}"><img src="http://127.0.0.1:9/x.png">'
    html = letter(tmp_path, "en").replace("<h2>", f"{body}<h2>")
    assert images_in(await pdf_of(html)) == 0


def test_the_fetcher_lets_through_only_the_bundled_fonts(tmp_path: Path) -> None:
    fetcher = engine.Fetcher(FONT_FILES)
    for refused in ((tmp_path / "x.ttf").as_uri(), (FONTS_DIR / "Inter-OFL.txt").as_uri()):
        with pytest.raises(ValueError, match="bundled fonts"):
            fetcher.fetch(refused)
    with pytest.raises(ValueError, match="disallowed protocol"):
        fetcher.fetch("https://example.invalid/font.ttf")
    fetched = fetcher.fetch((FONTS_DIR / "Inter-Regular.ttf").as_uri())
    try:
        assert fetched.read(4) == b"\x00\x01\x00\x00"  # A TrueType font.
    finally:
        fetched.close()
