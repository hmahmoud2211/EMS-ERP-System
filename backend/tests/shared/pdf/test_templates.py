"""Document templates: escaped, strict, and laid out in the document's language (D-127)."""

from pathlib import Path

import pytest
from jinja2 import UndefinedError

from app.shared.services.pdf.frame import DEFAULT_COLOR, Frame, Party
from app.shared.services.pdf.templates import Templates, css_string

FRAME = Frame(title="Synthetic", reference="SYN-1", issuer=Party("Synthetic Engineering Co."))


def page(directory: Path, name: str, text: str) -> Templates:
    (directory / name).write_text(text, "utf-8")
    return Templates(directory)


def test_text_in_the_margins_cannot_leave_its_css_string() -> None:
    assert css_string('a"b\\c</style>') == '"a\\22 b\\5c c\\3c /style\\3e "'
    assert css_string("صفحة") == '"صفحة"'


def test_values_are_escaped_and_a_missing_one_is_refused(tmp_path: Path) -> None:
    templates = page(tmp_path, "value.html", "{{ value }}")
    assert templates.render("value.html", "en", value="<script>x</script>") == (
        "&lt;script&gt;x&lt;/script&gt;"
    )
    with pytest.raises(UndefinedError):
        templates.render("value.html", "en")


def test_what_a_user_wrote_is_escaped_and_isolated(tmp_path: Path) -> None:
    templates = page(tmp_path, "natural.html", "{{ value | natural }}")
    rendered = templates.render("natural.html", "ar", value="<b>Synthetic Co.</b>")
    assert rendered == f"{chr(0x2068)}&lt;b&gt;Synthetic Co.&lt;/b&gt;{chr(0x2069)}"


@pytest.mark.parametrize(
    ("locale", "direction", "start"), [("en", "ltr", "left"), ("ar", "rtl", "right")]
)
def test_the_frame_reads_in_the_document_language(
    tmp_path: Path, locale: str, direction: str, start: str
) -> None:
    body = '{% extends "frame.html" %}{% block content %}<p>{{ body }}</p>{% endblock %}'
    html = page(tmp_path, "letter.html", body).render(
        "letter.html", locale, frame=FRAME, body='"quoted" <b>'
    )
    assert f'<html lang="{locale}" dir="{direction}">' in html
    assert f'@bottom-{start} {{\n    content: "SYN-1";' in html
    assert "<p>&#34;quoted&#34; &lt;b&gt;</p>" in html
    assert DEFAULT_COLOR in html


def test_a_colour_that_isnt_one_falls_back_to_the_default() -> None:
    assert Frame("x", "x", Party("x"), color="red; background: url(x)").color == DEFAULT_COLOR
    assert Frame("x", "x", Party("x"), color="#0B5FFF").color == "#0B5FFF"
