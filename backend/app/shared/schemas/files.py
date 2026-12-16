"""The files of a record: as it is given them, and as it shows them (D-092). Downloading one is a
request of its own, to `/files`."""

import uuid
from datetime import datetime
from typing import Annotated, Final

from pydantic import AfterValidator, Field

from app.shared.models.files import FileStatus
from app.shared.schemas.base import ResponseSchema

MAX_PAPERS: Final = 10


def _once_each(file_ids: list[uuid.UUID]) -> list[uuid.UUID]:
    return list(dict.fromkeys(file_ids))


# The papers of a record. The field says whose uploads they are, and for what.
PaperIds = Annotated[list[uuid.UUID], AfterValidator(_once_each), Field(max_length=MAX_PAPERS)]


class FileRead(ResponseSchema):
    id: uuid.UUID
    file_name: str
    content_type: str
    size_bytes: int
    # `pending_scan` files can't be downloaded yet; a `rejected` one never can.
    status: FileStatus
    created_at: datetime
