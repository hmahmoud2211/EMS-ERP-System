"""The file types the ERP accepts, and what each upload is for (SECURITY §11, D-092).

A module declares its purposes, each with the types it allows:

    registry.files.add_purposes("documents", FilePurpose("documents.version", DOCUMENT_TYPES))

Anything else is refused: HTML, SVG, scripts, executables, archives, and the old Office formats,
whose macros can't be told apart safely. The size limit comes from the type's category
(`FILE_MAX_IMAGE_BYTES` and so on).
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from app.core.config import Settings

PURPOSE: Final = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")
_OFFICE: Final = "application/vnd.openxmlformats-officedocument"


class FileCategory(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"
    DRAWING = "drawing"


@dataclass(frozen=True, slots=True)
class FileKind:
    content_type: str
    extensions: tuple[str, ...]
    category: FileCategory


JPEG: Final = FileKind("image/jpeg", ("jpg", "jpeg"), FileCategory.IMAGE)
PNG: Final = FileKind("image/png", ("png",), FileCategory.IMAGE)
WEBP: Final = FileKind("image/webp", ("webp",), FileCategory.IMAGE)
PDF: Final = FileKind("application/pdf", ("pdf",), FileCategory.DOCUMENT)
DOCX: Final = FileKind(f"{_OFFICE}.wordprocessingml.document", ("docx",), FileCategory.DOCUMENT)
XLSX: Final = FileKind(f"{_OFFICE}.spreadsheetml.sheet", ("xlsx",), FileCategory.DOCUMENT)
PPTX: Final = FileKind(f"{_OFFICE}.presentationml.presentation", ("pptx",), FileCategory.DOCUMENT)
TEXT: Final = FileKind("text/plain", ("txt",), FileCategory.DOCUMENT)
CSV: Final = FileKind("text/csv", ("csv",), FileCategory.DOCUMENT)
DWG: Final = FileKind("image/vnd.dwg", ("dwg",), FileCategory.DRAWING)
DXF: Final = FileKind("image/vnd.dxf", ("dxf",), FileCategory.DRAWING)

IMAGES: Final = (JPEG, PNG, WEBP)
OFFICE_FILES: Final = (DOCX, XLSX, PPTX)
TEXT_FILES: Final = (TEXT, CSV)
DRAWINGS: Final = (DWG, DXF)
ATTACHMENTS: Final = (*IMAGES, PDF, *OFFICE_FILES, *TEXT_FILES)
ALL_KINDS: Final = (*ATTACHMENTS, *DRAWINGS)


@dataclass(frozen=True, slots=True)
class FilePurpose:
    # `<module>.<name>`, e.g. `documents.version`.
    code: str
    kinds: tuple[FileKind, ...]

    def __post_init__(self) -> None:
        if not PURPOSE.fullmatch(self.code) or not self.kinds:
            msg = f"File purpose {self.code!r} must be `<module>.<name>` and allow some types"
            raise ValueError(msg)

    def kind(self, content_type: str) -> FileKind | None:
        return next((kind for kind in self.kinds if kind.content_type == content_type), None)


def max_bytes(kind: FileKind, settings: Settings) -> int:
    return {
        FileCategory.IMAGE: settings.file_max_image_bytes,
        FileCategory.DOCUMENT: settings.file_max_document_bytes,
        FileCategory.DRAWING: settings.file_max_drawing_bytes,
    }[kind.category]
