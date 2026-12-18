"""The PDF of an approved revision, kept with it in each language it was asked for (D-127).

It is made the first time somebody asks for it, then the same file is given every time after: what
the customer was sent stays as it was, even when the letterhead changes.
"""

import uuid
from typing import Final

from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.i18n import SUPPORTED_LOCALES
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import same_organization
from app.shared.models.tenant import TenantMixin

PDF: Final = "sales.quotation_pdf"
_LANGUAGES: Final = ", ".join(f"'{each}'" for each in SUPPORTED_LOCALES)


class QuotationPdf(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "quotation_pdfs"
    __audit__ = AuditPolicy(PDF)

    revision_id: Mapped[uuid.UUID]
    language: Mapped[str] = mapped_column(String(2))
    # The revision's own file: its readers download it.
    file_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("revision_id", "quotation_revisions", ondelete="CASCADE"),
        same_organization("file_id", "stored_files"),
        UniqueConstraint("organization_id", "revision_id", "language"),
        UniqueConstraint("organization_id", "file_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"language IN ({_LANGUAGES})", name="language_supported"),
    )
