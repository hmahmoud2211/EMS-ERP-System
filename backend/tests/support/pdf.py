"""What a PDF holds, without a PDF library: its objects, with every compressed stream opened."""

import re
import zlib
from typing import Final

_STREAM: Final = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.DOTALL)
_FONT: Final = re.compile(rb"/BaseFont\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9_#-]+)")


def opened(pdf: bytes) -> bytes:
    parts = [pdf]
    for stream in _STREAM.finditer(pdf):
        try:
            parts.append(zlib.decompress(stream.group(1)))
        except zlib.error:
            continue
    return b"\n".join(parts)


def fonts_in(pdf: bytes) -> set[str]:
    """The fonts it embeds, without their subset prefix."""
    return {name.decode() for name in _FONT.findall(opened(pdf))}


def images_in(pdf: bytes) -> int:
    return len(re.findall(rb"/Subtype\s*/Image", opened(pdf)))
