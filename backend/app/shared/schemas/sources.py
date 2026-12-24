"""The record that something is for, such as a project (`app.shared.services.record_sources`)."""

import uuid
from typing import Annotated

from pydantic import Field, StringConstraints

from app.shared.schemas.base import RequestSchema, ResponseSchema

type RecordType = Annotated[
    str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$", max_length=100)
]


class SourceRef(RequestSchema):
    type: RecordType = Field(description="Such as `projects.project`")
    id: uuid.UUID


class SourceRead(ResponseSchema):
    type: str
    id: uuid.UUID
