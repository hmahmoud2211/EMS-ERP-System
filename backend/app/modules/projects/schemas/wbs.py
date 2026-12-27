"""Schemas for the work breakdown structure (D-136)."""

import uuid
from typing import ClassVar

from pydantic import Field

from app.modules.projects.models.planning import MAX_ELEMENTS
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name


class WbsElementCreate(RequestSchema):
    name: Name
    parent_id: uuid.UUID | None = Field(default=None, description="At the top without one")
    position: int | None = Field(
        default=None, ge=1, le=MAX_ELEMENTS, description="Among those beside it; by default last"
    )


class WbsElementUpdate(UpdateSchema):
    """A new parent or position moves it with everything under it."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "position"})

    name: Name | None = None
    parent_id: uuid.UUID | None = None
    position: int | None = Field(default=None, ge=1, le=MAX_ELEMENTS)


class WbsElementRead(ResponseSchema):
    id: uuid.UUID
    code: str = Field(description="Where it stands, such as 1.2.1")
    name: str
    parent_id: uuid.UUID | None
    position: int
    version: int


class WorkBreakdown(ResponseSchema):
    """All of it, each part before those under it."""

    items: list[WbsElementRead]
