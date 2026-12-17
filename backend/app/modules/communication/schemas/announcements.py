"""Schemas for announcements (D-111)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.models.announcements import BODY_MAX_LENGTH, TITLE_MAX_LENGTH
from app.modules.organizations.interface import DepartmentSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.files import FileRead, PaperIds

type Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH)
]
type Body = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=BODY_MAX_LENGTH)
]
type Attachments = Annotated[
    PaperIds, Field(description="The caller's uploads for `communication.attachment`")
]


class AnnouncementCreate(RequestSchema):
    """In at least one language, each with a title and a body. Without a `department_id` it is for
    the whole organization."""

    title_en: Title | None = None
    title_ar: Title | None = None
    body_en: Body | None = None
    body_ar: Body | None = None
    department_id: uuid.UUID | None = None
    expires_on: date | None = Field(default=None, description="The last day it is shown")
    file_ids: Attachments = Field(default_factory=list)


class AnnouncementUpdate(UpdateSchema):
    """`file_ids` replaces the list."""

    title_en: Title | None = None
    title_ar: Title | None = None
    body_en: Body | None = None
    body_ar: Body | None = None
    department_id: uuid.UUID | None = None
    expires_on: date | None = None
    file_ids: Attachments | None = None


class AnnouncementListItem(ResponseSchema):
    id: uuid.UUID
    title_en: str | None
    title_ar: str | None
    # Null when it is for the whole organization.
    department: DepartmentSummary | None
    status: AnnouncementStatus
    published_at: datetime | None
    expires_on: date | None
    version: int
    created_at: datetime
    updated_at: datetime


class AnnouncementRead(AnnouncementListItem):
    body_en: str | None
    body_ar: str | None
    published_by: UserSummary | None
    files: list[FileRead]
    # Whether the caller may change, publish, or withdraw it.
    can_manage: bool
