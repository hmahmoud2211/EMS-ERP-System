"""A file as its record shows it (D-092). Downloading it is a request of its own, to `/files`."""

import uuid
from datetime import datetime

from app.shared.models.files import FileStatus
from app.shared.schemas.base import ResponseSchema


class FileRead(ResponseSchema):
    id: uuid.UUID
    file_name: str
    content_type: str
    size_bytes: int
    # `pending_scan` files can't be downloaded yet; a `rejected` one never can.
    status: FileStatus
    created_at: datetime
