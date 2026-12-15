"""Document categories and retention policies: each organization's own (DATABASE_SCHEMA §11)."""

import uuid
from typing import Final

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.documents.enums import RetentionAction
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

CODE_PATTERN: Final = "^[a-z][a-z0-9_]{1,59}$"
# A day to a century.
RETAIN_DAYS_RANGE: Final = (1, 36_525)


class RetentionPolicy(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """How long a document is kept after its last upload, and what happens then. The periods are
    the organization's to set: none is built in (Q-007)."""

    __tablename__ = "retention_policies"
    __audit__ = AuditPolicy("documents.retention_policy")

    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    retain_days: Mapped[int]
    action: Mapped[str] = mapped_column(String(10))
    # An inactive one can't be newly chosen. Documents already under it stay under it.
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"code ~ '{CODE_PATTERN}'", name="code_format"),
        any_present("name_present", "name_en", "name_ar"),
        between("retain_days", RETAIN_DAYS_RANGE),
        enum_check("action", RetentionAction),
    )


class DocumentCategory(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "document_categories"
    __audit__ = AuditPolicy("documents.category")

    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # What a new document of the category is kept under.
    retention_policy_id: Mapped[uuid.UUID | None]
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        same_organization("retention_policy_id", "retention_policies"),
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "retention_policy_id"),
        CheckConstraint(f"code ~ '{CODE_PATTERN}'", name="code_format"),
        any_present("name_present", "name_en", "name_ar"),
    )
