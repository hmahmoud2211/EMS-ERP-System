"""The WeasyPrint side of `render_pdf`, imported only when a document is made: it loads Pango.

`@font-face` is honoured only with a `FontConfiguration`, which the stylesheet and the render must
share; without one, WeasyPrint quietly falls back to the machine's fonts.
"""

from collections.abc import Collection
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname

from weasyprint import CSS, HTML
from weasyprint.text.fonts import FontConfiguration
from weasyprint.urls import URLFetcher


class Fetcher(URLFetcher):  # type: ignore[misc]  # WeasyPrint has no type information.
    """Only the bundled fonts, and images written into the document. WeasyPrint leaves out what
    it can't fetch."""

    def __init__(self, fonts: Collection[Path]) -> None:
        super().__init__(allowed_protocols={"data", "file"})
        self.fonts = frozenset(fonts)

    def fetch(self, url: str, headers: Any = None) -> Any:
        if url.startswith("file:") and Path(url2pathname(urlsplit(url).path)) not in self.fonts:
            msg = "A document may load only its bundled fonts"
            raise ValueError(msg)
        return super().fetch(url, headers)


def write_pdf(html: str, font_faces: str, fonts: Collection[Path]) -> bytes:
    configuration = FontConfiguration()
    fetcher = Fetcher(fonts)
    faces = CSS(string=font_faces, font_config=configuration, url_fetcher=fetcher)
    document = HTML(string=html, url_fetcher=fetcher)
    pdf: bytes = document.write_pdf(stylesheets=[faces], font_config=configuration)
    return pdf
