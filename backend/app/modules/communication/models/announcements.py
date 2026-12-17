"""What an organization, or one of its departments, tells its people (DATABASE_SCHEMA §24, D-111).

It is written in English, in Arabic, or in both. Once published it can still be corrected, or
withdrawn, and it is kept: what people were told stays on record.
"""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.communication.enums import AnnouncementStatus
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of an announcement, for its notification and its files.
ANNOUNCEMENT_TYPE: Final = "communication.announcement"
TITLE_MAX_LENGTH: Final = 200
BODY_MAX_LENGTH: Final = 10_000


class Announcement(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "announcements"
    __audit__ = AuditPolicy(ANNOUNCEMENT_TYPE)

    title_en: Mapped[str | None] = mapped_column(String(TITLE_MAX_LENGTH))
    title_ar: Mapped[str | None] = mapped_column(String(TITLE_MAX_LENGTH))
    body_en: Mapped[str | None] = mapped_column(Text)
    body_ar: Mapped[str | None] = mapped_column(Text)
    # Those who work in the department, or in one under it. None: the whole organization.
    department_id: Mapped[uuid.UUID | None]
    status: Mapped[str] = mapped_column(String(20), server_default=AnnouncementStatus.DRAFT.value)
    published_at: Mapped[datetime | None]
    published_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))
    # The last day it is shown. None: until somebody withdraws it.
    expires_on: Mapped[date | None]

    __table_args__ = (
        same_organization("department_id", "departments"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "status", "published_at"),
        Index(None, "organization_id", "department_id"),
        enum_check("status", AnnouncementStatus),
        any_present("written", "title_en", "title_ar"),
        CheckConstraint("(title_en IS NULL) = (body_en IS NULL)", name="english_complete"),
        CheckConstraint("(title_ar IS NULL) = (body_ar IS NULL)", name="arabic_complete"),
        CheckConstraint("(status = 'draft') = (published_at IS NULL)", name="published_at_matches"),
        CheckConstraint(
            f"char_length(body_en) <= {BODY_MAX_LENGTH}"
            f" AND char_length(body_ar) <= {BODY_MAX_LENGTH}",
            name="body_length",
        ),
    )
