"""Documents and their versions (DATABASE_SCHEMA §11, D-092).

A document is what people see: its number, title, place, and level. Its bytes are in its versions,
one stored file each. Versions are never changed, only added; a decision of the approval engine
marks the version it was about.
"""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.documents.enums import Confidentiality, DocumentStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of a document, for its files, its approval, and its notifications.
DOCUMENT_TYPE: Final = "documents.document"
TITLE_MAX_LENGTH: Final = 200
DESCRIPTION_MAX_LENGTH: Final = 2000
NOTE_MAX_LENGTH: Final = 500
TAG_MAX_LENGTH: Final = 50
REMIND_DAYS_RANGE: Final = (0, 365)


class Document(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "documents"
    # The jobs' own bookkeeping isn't a change of the document.
    __audit__ = AuditPolicy(
        DOCUMENT_TYPE, ignored=frozenset({"reminded_for", "retention_applied_at"})
    )

    number: Mapped[str] = mapped_column(String(40), sort_order=-80)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    # None at the top level.
    folder_id: Mapped[uuid.UUID | None]
    category_id: Mapped[uuid.UUID | None]
    confidentiality: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12))
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(TAG_MAX_LENGTH)), server_default="{}")
    # Whose document it is: their place decides which scopes reach it.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    current_version_no: Mapped[int] = mapped_column(server_default="1")
    expires_on: Mapped[date | None]
    remind_days_before: Mapped[int] = mapped_column(SmallInteger, server_default="30")
    # The expiry date its owner was last reminded of.
    reminded_for: Mapped[date | None]
    search_text: Mapped[str] = search_column("number", "title")
    retention_policy_id: Mapped[uuid.UUID | None]
    # When the policy was last carried out; a new version starts the period again.
    retention_applied_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("folder_id", "document_folders"),
        same_organization("category_id", "document_categories"),
        same_organization("retention_policy_id", "retention_policies"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "folder_id"),
        Index(None, "organization_id", "category_id"),
        Index(None, "organization_id", "owner_user_id"),
        Index("ix_documents_tags", "tags", postgresql_using="gin"),
        search_index(),
        Index("ix_documents_expiry", "expires_on", postgresql_where=text("expires_on IS NOT NULL")),
        Index(
            "ix_documents_retention",
            "retention_policy_id",
            postgresql_where=text("retention_policy_id IS NOT NULL"),
        ),
        enum_check("confidentiality", Confidentiality),
        enum_check("status", DocumentStatus),
        between("remind_days_before", REMIND_DAYS_RANGE),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
    )


class DocumentVersion(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "document_versions"
    __audit__ = AuditPolicy("documents.document_version")

    document_id: Mapped[uuid.UUID]
    version_no: Mapped[int]
    file_id: Mapped[uuid.UUID]
    # What changed, in the uploader's words.
    change_note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    approved_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("document_id", "documents", ondelete="CASCADE"),
        same_organization("file_id", "stored_files"),
        UniqueConstraint("document_id", "version_no"),
        UniqueConstraint("file_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint("version_no >= 1", name="version_no_positive"),
    )
