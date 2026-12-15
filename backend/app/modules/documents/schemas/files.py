"""Schemas for uploading and downloading files (API_CONVENTIONS §11, D-092)."""

import uuid
from datetime import datetime

from pydantic import Field

from app.shared.models.files import FILE_NAME_MAX_LENGTH, FileStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema


class UploadSessionCreate(RequestSchema):
    """What the app is about to send. Storage takes exactly this type and size, nothing else."""

    purpose: str = Field(min_length=1, max_length=60, examples=["documents.version"])
    file_name: str = Field(min_length=1, max_length=FILE_NAME_MAX_LENGTH * 2)
    content_type: str = Field(min_length=1, max_length=100, examples=["application/pdf"])
    size_bytes: int = Field(gt=0)


class UploadSessionRead(ResponseSchema):
    """`PUT` the bytes to `upload_url` with exactly `required_headers`, before `expires_at`."""

    upload_session_id: uuid.UUID
    upload_url: str
    required_headers: dict[str, str]
    expires_at: datetime


class FileRead(ResponseSchema):
    id: uuid.UUID
    file_name: str
    content_type: str
    size_bytes: int
    # `pending_scan` files can't be downloaded yet; a `rejected` one never can.
    status: FileStatus
    created_at: datetime


class DownloadUrlRead(ResponseSchema):
    url: str
    expires_at: datetime
