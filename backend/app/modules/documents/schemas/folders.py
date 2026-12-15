"""Schemas for document folders (D-092)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import StringConstraints

from app.modules.documents.enums import Confidentiality
from app.modules.documents.models.folders import FOLDER_NAME_MAX_LENGTH
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema

FolderName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=FOLDER_NAME_MAX_LENGTH),
]


class FolderCreate(RequestSchema):
    """Without a `parent_id` the folder is at the top level. Its level can't be lower than its
    parent's, nor one the caller can't see."""

    name: FolderName
    parent_id: uuid.UUID | None = None
    confidentiality: Confidentiality = Confidentiality.INTERNAL


class FolderUpdate(UpdateSchema):
    """`parent_id` moves the folder with everything in it; null moves it to the top level.
    Raising its level raises that of the folders inside."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "confidentiality"})

    name: FolderName | None = None
    parent_id: uuid.UUID | None = None
    confidentiality: Confidentiality | None = None


class FolderSummary(ResponseSchema):
    id: uuid.UUID
    name: str
    confidentiality: Confidentiality


class FolderListItem(FolderSummary):
    parent_id: uuid.UUID | None
    version: int
    created_at: datetime
    updated_at: datetime


class FolderRead(FolderListItem):
    # The folders above it, from the top: the breadcrumb.
    ancestors: list[FolderSummary]
