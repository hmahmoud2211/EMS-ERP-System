"""Document folders: a tree per organization (DATABASE_SCHEMA §11, D-092)."""

import uuid
from typing import Final

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.documents.enums import Confidentiality
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

FOLDER_NAME_MAX_LENGTH: Final = 120
UNIQUE_NAME: Final = "uq_document_folders_name"


class DocumentFolder(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "document_folders"
    __audit__ = AuditPolicy("documents.folder")

    parent_id: Mapped[uuid.UUID | None]
    name: Mapped[str] = mapped_column(String(FOLDER_NAME_MAX_LENGTH))
    # Never lower than its parent's. It applies to every document inside, whatever their own.
    confidentiality: Mapped[str] = mapped_column(
        String(12), server_default=Confidentiality.INTERNAL.value
    )

    __table_args__ = (
        same_organization("parent_id", "document_folders"),
        UniqueConstraint("organization_id", "id"),
        # One name per place, whatever its case; top-level folders share the null parent.
        Index(
            UNIQUE_NAME,
            "organization_id",
            "parent_id",
            func.lower(name),
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
        enum_check("confidentiality", Confidentiality),
        CheckConstraint("parent_id <> id", name="not_its_own_parent"),
    )
