"""Schemas for documents, their versions, and their actions (D-092)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import AfterValidator, Field, StringConstraints

from app.modules.approvals.interface import InstanceStatus
from app.modules.documents.enums import Confidentiality, DocumentStatus
from app.modules.documents.models.documents import (
    DESCRIPTION_MAX_LENGTH,
    NOTE_MAX_LENGTH,
    REMIND_DAYS_RANGE,
    TAG_MAX_LENGTH,
    TITLE_MAX_LENGTH,
)
from app.modules.documents.schemas.catalogs import CatalogSummary, RetentionPolicySummary
from app.modules.documents.schemas.files import FileRead
from app.modules.documents.schemas.folders import FolderSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema

MAX_TAGS = 20


def _text(max_length: int) -> StringConstraints:
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)


type Title = Annotated[str, _text(TITLE_MAX_LENGTH)]
type Description = Annotated[str, _text(DESCRIPTION_MAX_LENGTH)]
type Note = Annotated[str, _text(NOTE_MAX_LENGTH)]
type RemindDays = Annotated[int, Field(ge=REMIND_DAYS_RANGE[0], le=REMIND_DAYS_RANGE[1])]
# In lower case, so that a tag is one tag however it was typed.
type Tag = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=1, max_length=TAG_MAX_LENGTH
    ),
]
type Tags = Annotated[
    list[Tag], Field(max_length=MAX_TAGS), AfterValidator(lambda tags: list(dict.fromkeys(tags)))
]


class DocumentCreate(RequestSchema):
    """A draft owned by the caller, whose first version is `file_id`: a file they uploaded for
    `documents.version`. Its category's retention policy applies to it."""

    title: Title
    file_id: uuid.UUID
    description: Description | None = None
    folder_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    confidentiality: Confidentiality = Confidentiality.INTERNAL
    tags: Tags = Field(default_factory=list)
    expires_on: date | None = None
    remind_days_before: RemindDays = 30


class DocumentUpdate(UpdateSchema):
    """Not while the document is in review or archived. A new owner must be a member of the
    organization whom the caller's `documents.update` covers."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"title", "confidentiality", "tags", "remind_days_before", "owner_user_id"}
    )

    title: Title | None = None
    description: Description | None = None
    folder_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None
    confidentiality: Confidentiality | None = None
    tags: Tags | None = None
    expires_on: date | None = None
    remind_days_before: RemindDays | None = None
    owner_user_id: uuid.UUID | None = None


class VersionCreate(ActionRequest):
    """A new version of the document. An approved or rejected document becomes a draft again."""

    file_id: uuid.UUID
    change_note: Note | None = None


class DocumentSubmit(ActionRequest):
    """`request_type_id` chooses how it is approved, where the organization has several request
    types for documents (`GET /request-catalog`)."""

    request_type_id: uuid.UUID | None = None


class DocumentWithdraw(ActionRequest):
    comment: Note | None = None


class RetentionPolicyChoice(ActionRequest):
    """Null lifts the policy."""

    retention_policy_id: uuid.UUID | None


class VersionRead(ResponseSchema):
    version_no: int
    file: FileRead
    change_note: str | None
    approved_at: datetime | None
    created_by: UserSummary | None
    created_at: datetime


class VersionList(ResponseSchema):
    """Newest first."""

    items: list[VersionRead]


class DocumentListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    folder_id: uuid.UUID | None
    category: CatalogSummary | None
    confidentiality: Confidentiality
    status: DocumentStatus
    tags: list[str]
    expires_on: date | None
    owner: UserSummary | None
    current_version_no: int
    file: FileRead
    version: int
    created_at: datetime
    updated_at: datetime


class DocumentApproval(ResponseSchema):
    """The document's latest approval."""

    workflow_instance_id: uuid.UUID
    status: InstanceStatus
    current_step_order: int | None
    submitted_at: datetime
    completed_at: datetime | None


class DocumentRead(DocumentListItem):
    description: str | None
    remind_days_before: int
    folder: FolderSummary | None
    # The stricter of its own level and its folder's: what readers need.
    effective_confidentiality: Confidentiality
    retention_policy: RetentionPolicySummary | None
    # When its retention period ends; until then it can't be deleted.
    retained_until: datetime | None
    approval: DocumentApproval | None
    # What the caller's scopes allow on this document, for the app's buttons. The API checks again.
    can_update: bool
    can_delete: bool


class DocumentDownloadRead(ResponseSchema):
    id: uuid.UUID
    version_no: int
    file_name: str
    user: UserSummary | None
    occurred_at: datetime
