"""HTML to PDF with WeasyPrint (D-042, D-127, R-006).

WeasyPrint shapes Arabic with Pango and HarfBuzz. It needs Pango on the machine, so `engine` is
imported when a document is made, never when the app starts.

The fonts are the app's own (DESIGN_SYSTEM §4): Inter for Latin text and IBM Plex Sans Arabic for
Arabic, under the SIL Open Font License, whose text is beside them. A document may load those fonts
and images written into it (`data:`), and nothing else: no other file, and no network.
"""

import asyncio
import importlib
from pathlib import Path
from typing import Final

FONTS_DIR: Final = Path(__file__).parent / "fonts"
LATIN: Final = "Inter"
ARABIC: Final = "IBM Plex Sans Arabic"
_FACES: Final = (
    (LATIN, 400, "Inter-Regular.ttf"),
    (LATIN, 700, "Inter-Bold.ttf"),
    (ARABIC, 400, "IBMPlexSansArabic-Regular.ttf"),
    (ARABIC, 700, "IBMPlexSansArabic-Bold.ttf"),
)
FONT_FILES: Final = frozenset(FONTS_DIR / name for _, _, name in _FACES)
FONT_FACES: Final = "\n".join(
    f'@font-face {{ font-family: "{family}"; font-weight: {weight}; '
    f'src: url("{(FONTS_DIR / name).as_uri()}"); }}'
    for family, weight, name in _FACES
)


def render_pdf(html: str) -> bytes:
    """Blocking: a few hundred milliseconds for a page."""
    engine = importlib.import_module("app.shared.services.pdf.engine")
    pdf: bytes = engine.write_pdf(html, FONT_FACES, FONT_FILES)
    return pdf


async def pdf_of(html: str) -> bytes:
    """In a thread, so that the API goes on answering others meanwhile."""
    return await asyncio.to_thread(render_pdf, html)
