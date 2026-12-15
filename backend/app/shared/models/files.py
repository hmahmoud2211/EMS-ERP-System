"""Stored files and who downloaded them (SECURITY §11, DATABASE_SCHEMA §8, D-092).

A file starts as an upload: the app puts its bytes into a quarantine, and the API inspects them
before the file becomes `available`. It then belongs to at most one record, named by
`entity_type` and `entity_id`, whose own rules decide who may download it. The bytes are in private
object storage, under keys made from the file's id, never from its name.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Final

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.base import Base, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check
from app.shared.models.tenant import TenantMixin

FILE_NAME_MAX_LENGTH: Final = 200


class FileStatus(StrEnum):
    # Waiting for the app to send the bytes and say so.
    UPLOADING = "uploading"
    # Inspected, and waiting for the malware scan.
    PENDING_SCAN = "pending_scan"
    AVAILABLE = "available"
    # Refused; its bytes are gone.
    REJECTED = "rejected"
    # Its record no longer needs it; the cleanup job deletes the bytes, then the row.
    RELEASED = "released"


class Rejection(StrEnum):
    # Not the declared size.
    SIZE = "size"
    # Not the declared type, or no type that is allowed.
    TYPE = "type"
    # An Office file with macros.
    MACROS = "macros"
    # An image that can't be read, or has too many pixels.
    IMAGE = "image"
    MALWARE = "malware"


class StoredFile(UuidPrimaryKeyMixin, TenantMixin, Base):
    __tablename__ = "stored_files"

    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # `<module>.<name>`: what it was uploaded for, which decides the allowed types.
    purpose: Mapped[str] = mapped_column(String(60))
    # Sanitized, for display and the download's name only.
    file_name: Mapped[str] = mapped_column(String(FILE_NAME_MAX_LENGTH))
    # Declared, then confirmed from the content.
    content_type: Mapped[str] = mapped_column(String(100))
    # Declared, then the stored size, which differs for a re-encoded image.
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    # Of the stored bytes, in hexadecimal; set with the inspection.
    sha256: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(12), server_default=FileStatus.UPLOADING.value)
    rejection: Mapped[str | None] = mapped_column(String(10))
    entity_type: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    completed_at: Mapped[datetime | None]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "entity_type", "entity_id"),
        Index("ix_stored_files_scan", "id", postgresql_where=text("status = 'pending_scan'")),
        Index(
            "ix_stored_files_unattached", "created_at", postgresql_where=text("entity_id IS NULL")
        ),
        enum_check("status", FileStatus),
        enum_check("rejection", Rejection),
        CheckConstraint("size_bytes > 0", name="size_positive"),
        CheckConstraint("(entity_type IS NULL) = (entity_id IS NULL)", name="entity_pair"),
        CheckConstraint("(status = 'rejected') = (rejection IS NOT NULL)", name="rejection_status"),
        CheckConstraint(
            "status NOT IN ('pending_scan', 'available') OR sha256 IS NOT NULL", name="inspected"
        ),
    )

    @property
    def quarantine_key(self) -> str:
        return f"quarantine/{self.id}"

    @property
    def object_key(self) -> str:
        return f"files/{self.id}"


class FileDownload(UuidPrimaryKeyMixin, TenantMixin, Base):
    """A download URL handed out (requirements §19, download history)."""

    __tablename__ = "file_downloads"

    file_id: Mapped[uuid.UUID]
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "file_id"],
            ["stored_files.organization_id", "stored_files.id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "file_id", "occurred_at"),
    )
