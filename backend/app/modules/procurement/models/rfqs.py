"""Requests for quotation: which suppliers are asked for the lines of an approved purchase request
(DATABASE_SCHEMA §19, BUSINESS_WORKFLOWS B4, D-168)."""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.procurement.enums import RfqStatus
from app.modules.procurement.models.requests import CANCEL_REASON_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization, search_column, search_index
from app.shared.models.tenant import TenantMixin

# The entity type of a request for quotation, for its number, search results, and documents.
RFQ: Final = "procurement.rfq"
RFQ_NOTES_MAX_LENGTH: Final = 4000


class Rfq(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """Its version moves with every quotation written down for it, so nobody selects one from a
    comparison that has changed since."""

    __tablename__ = "rfqs"
    __audit__ = AuditPolicy(RFQ)

    number: Mapped[str] = mapped_column(String(40), sort_order=-85)
    title: Mapped[str] = mapped_column(String(200), sort_order=-80)
    purchase_request_id: Mapped[uuid.UUID]
    # What the suppliers are told beside the lines, such as where to deliver.
    notes: Mapped[str | None] = mapped_column(Text)
    # The last day to answer. A later quotation is still written down, and shown as late.
    respond_by: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(20), server_default=RfqStatus.DRAFT.value)
    sent_at: Mapped[datetime | None]
    closed_at: Mapped[datetime | None]
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(CANCEL_REASON_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("purchase_request_id", "purchase_requests"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "status"),
        Index(None, "organization_id", "purchase_request_id"),
        search_index(),
        enum_check("status", RfqStatus),
        CheckConstraint("(status = 'draft') = (sent_at IS NULL)", name="sent_has_time"),
        CheckConstraint("(status = 'closed') = (closed_at IS NOT NULL)", name="closed_has_time"),
        CheckConstraint(
            "(status = 'cancelled') = (cancelled_at IS NOT NULL)"
            " AND (cancelled_at IS NULL) = (cancel_reason IS NULL)",
            name="cancelled_has_a_reason",
        ),
        CheckConstraint(f"char_length(notes) <= {RFQ_NOTES_MAX_LENGTH}", name="notes_length"),
    )


class RfqLine(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """A line of the purchase request that quotations are asked for. An approved request doesn't
    change, so what it asks for is read there."""

    __tablename__ = "rfq_lines"
    __audit__ = AuditPolicy("procurement.rfq_line")

    rfq_id: Mapped[uuid.UUID]
    purchase_request_line_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("rfq_id", "rfqs", ondelete="CASCADE"),
        same_organization(
            "purchase_request_line_id", "purchase_request_lines", name="fk_rfq_lines_request_line"
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("rfq_id", "purchase_request_line_id"),
    )


class RfqSupplier(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """A supplier that is asked, and whom to ask there."""

    __tablename__ = "rfq_suppliers"
    __audit__ = AuditPolicy("procurement.rfq_supplier")

    rfq_id: Mapped[uuid.UUID]
    supplier_id: Mapped[uuid.UUID]
    contact_id: Mapped[uuid.UUID | None]
    # The supplier won't quote.
    declined_at: Mapped[datetime | None]
    decline_note: Mapped[str | None] = mapped_column(String(500))

    __table_args__ = (
        same_organization("rfq_id", "rfqs", ondelete="CASCADE"),
        same_organization("supplier_id", "suppliers"),
        # The contact is the supplier's.
        ForeignKeyConstraint(
            ["organization_id", "supplier_id", "contact_id"],
            [
                "supplier_contacts.organization_id",
                "supplier_contacts.supplier_id",
                "supplier_contacts.id",
            ],
            name="fk_rfq_suppliers_contact",
        ),
        UniqueConstraint("organization_id", "id"),
        # What a quotation refers to, so that it is from a supplier that was asked.
        UniqueConstraint("organization_id", "rfq_id", "supplier_id"),
        Index(None, "organization_id", "supplier_id"),
        CheckConstraint(
            "decline_note IS NULL OR declined_at IS NOT NULL", name="note_of_a_refusal"
        ),
    )
