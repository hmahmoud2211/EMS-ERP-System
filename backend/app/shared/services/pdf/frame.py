"""What every document shows around its content (D-127).

The organization that issues it, with its brand colour and logo (D-074); the document's reference,
at the foot of each page; and, on a draft, a watermark that says it is not final.
"""

import base64
import re
from dataclasses import dataclass
from typing import Final

# The app's brand colour while an organization has none of its own (DESIGN_SYSTEM §6).
DEFAULT_COLOR: Final = "#2563EB"
_COLOR: Final = re.compile(r"#[0-9A-Fa-f]{6}")


@dataclass(frozen=True)
class Party:
    """Who issues a document, or whom it is for: a name, and the lines under it."""

    name: str
    lines: tuple[str, ...] = ()


@dataclass(frozen=True)
class Frame:
    title: str
    # At the foot of each page, such as the document's number.
    reference: str
    issuer: Party
    color: str = DEFAULT_COLOR
    # A `data:` URI: a document fetches nothing.
    logo: str | None = None
    watermark: str | None = None

    def __post_init__(self) -> None:
        if not _COLOR.fullmatch(self.color):
            object.__setattr__(self, "color", DEFAULT_COLOR)


def data_uri(content: bytes, content_type: str) -> str:
    return f"data:{content_type};base64,{base64.b64encode(content).decode('ascii')}"
