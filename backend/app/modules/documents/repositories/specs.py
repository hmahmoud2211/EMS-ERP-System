"""List-endpoint specifications of the documents module (API_CONVENTIONS §6)."""

from app.modules.documents.enums import Confidentiality, DocumentStatus, RetentionAction
from app.modules.documents.models import (
    Document,
    DocumentCategory,
    DocumentFolder,
    DocumentLink,
    RetentionPolicy,
)
from app.shared.models.files import FileDownload
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

DOCUMENT_SPEC = QuerySpec(
    tiebreaker=Document.id,
    default_sort=("title",),
    filters=(
        FilterField("folder_id", Document.folder_id, FieldType.UUID, nullable=True),
        FilterField("category_id", Document.category_id, FieldType.UUID, nullable=True),
        FilterField("status", Document.status, FieldType.CHOICE, choices=tuple(DocumentStatus)),
        FilterField(
            "confidentiality",
            Document.confidentiality,
            FieldType.CHOICE,
            choices=tuple(Confidentiality),
        ),
        FilterField("owner_user_id", Document.owner_user_id, FieldType.UUID),
        FilterField("tag", Document.tags, FieldType.STRING_LIST),
        FilterField("expires_on", Document.expires_on, FieldType.DATE, nullable=True),
        FilterField("created_at", Document.created_at, FieldType.DATETIME),
    ),
    sorts=(
        SortField("title", Document.title, FieldType.STRING),
        SortField("number", Document.number, FieldType.STRING),
        SortField("expires_on", Document.expires_on, FieldType.DATE, nullable=True),
        SortField("created_at", Document.created_at, FieldType.DATETIME),
        SortField("updated_at", Document.updated_at, FieldType.DATETIME),
    ),
    search_columns=(Document.title, Document.number),
)

FOLDER_SPEC = QuerySpec(
    tiebreaker=DocumentFolder.id,
    default_sort=("name",),
    filters=(FilterField("parent_id", DocumentFolder.parent_id, FieldType.UUID, nullable=True),),
    sorts=(
        SortField("name", DocumentFolder.name, FieldType.STRING),
        SortField("created_at", DocumentFolder.created_at, FieldType.DATETIME),
    ),
    search_columns=(DocumentFolder.name,),
)

CATEGORY_SPEC = QuerySpec(
    tiebreaker=DocumentCategory.id,
    default_sort=("code",),
    filters=(FilterField("active", DocumentCategory.active, FieldType.BOOLEAN),),
    sorts=(
        SortField("code", DocumentCategory.code, FieldType.STRING),
        SortField("created_at", DocumentCategory.created_at, FieldType.DATETIME),
    ),
    search_columns=(DocumentCategory.code, DocumentCategory.name_en, DocumentCategory.name_ar),
)

RETENTION_POLICY_SPEC = QuerySpec(
    tiebreaker=RetentionPolicy.id,
    default_sort=("code",),
    filters=(
        FilterField("active", RetentionPolicy.active, FieldType.BOOLEAN),
        FilterField(
            "action", RetentionPolicy.action, FieldType.CHOICE, choices=tuple(RetentionAction)
        ),
    ),
    sorts=(
        SortField("code", RetentionPolicy.code, FieldType.STRING),
        SortField("created_at", RetentionPolicy.created_at, FieldType.DATETIME),
    ),
    search_columns=(RetentionPolicy.code, RetentionPolicy.name_en, RetentionPolicy.name_ar),
)

DOWNLOAD_SPEC = QuerySpec(
    tiebreaker=FileDownload.id,
    default_sort=("-occurred_at",),
    filters=(
        FilterField("user_id", FileDownload.user_id, FieldType.UUID),
        FilterField("occurred_at", FileDownload.occurred_at, FieldType.DATETIME),
    ),
    sorts=(SortField("occurred_at", FileDownload.occurred_at, FieldType.DATETIME),),
)

# A record's documents: the latest link first. The list joins each link's document.
LINK_SPEC = QuerySpec(
    tiebreaker=DocumentLink.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Document.status, FieldType.CHOICE, choices=tuple(DocumentStatus)),
    ),
    sorts=(
        SortField("created_at", DocumentLink.created_at, FieldType.DATETIME),
        SortField("title", Document.title, FieldType.STRING),
    ),
    search_columns=(Document.title, Document.number),
)
