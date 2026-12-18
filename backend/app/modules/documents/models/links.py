"""Links from library documents to other modules' records (DATABASE_SCHEMA §11, D-125).

A document stays one, in the library, with its versions, approval, and level. A link makes it one
of a record's documents too, such as a customer's. The record's module says who sees the record and
who may change it (`shared/services/linked_records.py`), so the link has no foreign key to it.
"""

import uuid
from typing import Final

from sqlalchemy import Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import same_organization
from app.shared.models.tenant import TenantMixin

RECORD_TYPE_MAX_LENGTH: Final = 100


class DocumentLink(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "document_links"
    __audit__ = AuditPolicy("documents.document_link")

    document_id: Mapped[uuid.UUID]
    # The record's type, such as `crm.customer`, and its id.
    record_type: Mapped[str] = mapped_column(String(RECORD_TYPE_MAX_LENGTH))
    record_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("document_id", "documents", ondelete="CASCADE"),
        UniqueConstraint("document_id", "record_type", "record_id"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "record_type", "record_id"),
    )
