"""Tenders and their deadlines (DATABASE_SCHEMA §17, D-129)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.tenders.enums import CLOSED, HANDED_IN, DeadlineKind, TenderKind, TenderStatus
from app.modules.users.interface import User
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

TENDER: Final = "tenders.tender"
DEADLINE: Final = "tenders.tender_deadline"

MONEY: Final = Numeric(19, 4)
TITLE_MAX_LENGTH: Final = 200
REFERENCE_MAX_LENGTH: Final = 100
DESCRIPTION_MAX_LENGTH: Final = 4000
NOTE_MAX_LENGTH: Final = 1000
# Up to four weeks before: a site visit is planned well ahead.
REMINDER_MINUTES: Final = (0, 28 * 24 * 60)


def _listed(values: frozenset[TenderStatus]) -> str:
    return ", ".join(f"'{value}'" for value in sorted(values))


class Tender(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """A customer's request for an offer: an RFQ, an RFP, or a public or private tender. Its
    version covers its deadlines too: every change to one moves it on."""

    __tablename__ = "tenders"
    __audit__ = AuditPolicy(TENDER)

    number: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    # The issuer, and the opportunity it is part of: one of theirs.
    customer_id: Mapped[uuid.UUID]
    opportunity_id: Mapped[uuid.UUID | None]
    # Whoever prepares it: the scope of a grant reaches the tenders of the people in it.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # The issuer's own number for it.
    reference: Mapped[str | None] = mapped_column(String(REFERENCE_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"))
    estimated_value: Mapped[Decimal | None] = mapped_column(MONEY)
    # Its submission deadline's, kept with it for its lists.
    submission_due_at: Mapped[datetime]
    needs_technical_offer: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    needs_commercial_offer: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    # The commercial offer: a quotation to the issuer.
    quotation_id: Mapped[uuid.UUID | None]
    # The technical offer: one of the documents linked to the tender. Unlinking it clears this.
    technical_link_id: Mapped[uuid.UUID | None]
    status: Mapped[str] = mapped_column(String(20), server_default=TenderStatus.OPEN.value)
    submitted_at: Mapped[datetime | None]
    # The quotation's revision that was handed in.
    submitted_revision_no: Mapped[int | None] = mapped_column(SmallInteger)
    # When it was awarded, lost, declined, or cancelled, and what was said.
    outcome_on: Mapped[date | None]
    outcome_note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    awarded_value: Mapped[Decimal | None] = mapped_column(MONEY)
    search_text: Mapped[str] = search_column("number", "title", "reference")

    __table_args__ = (
        same_organization("customer_id", "customers"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "quotation_id"],
            ["quotations.organization_id", "quotations.customer_id", "quotations.id"],
        ),
        # PostgreSQL 15 and later clear the one column, and leave the organization.
        ForeignKeyConstraint(
            ["organization_id", "technical_link_id"],
            ["document_links.organization_id", "document_links.id"],
            ondelete="SET NULL (technical_link_id)",
        ),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        # A quotation is the offer of one tender at most.
        Index(
            "uq_tenders_quotation",
            "organization_id",
            "quotation_id",
            unique=True,
            postgresql_where=text("quotation_id IS NOT NULL"),
        ),
        Index(None, "organization_id", "customer_id", "opportunity_id"),
        Index(None, "organization_id", "owner_user_id", "status"),
        Index(None, "organization_id", "submission_due_at"),
        Index(None, "organization_id", "technical_link_id"),
        Index(None, "currency_code"),
        search_index(),
        enum_check("kind", TenderKind),
        enum_check("status", TenderStatus),
        CheckConstraint(
            "needs_technical_offer OR needs_commercial_offer", name="asks_for_an_offer"
        ),
        CheckConstraint("estimated_value >= 0", name="estimated_value_not_negative"),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
        CheckConstraint(
            f"status NOT IN ({_listed(HANDED_IN)}) OR submitted_at IS NOT NULL",
            name="handed_in_has_time",
        ),
        CheckConstraint(
            f"submitted_at IS NULL OR status IN ({_listed(HANDED_IN | {TenderStatus.CANCELLED})})",
            name="unsubmitted_has_no_time",
        ),
        CheckConstraint(
            f"(status IN ({_listed(CLOSED)})) = (outcome_on IS NOT NULL)", name="closed_has_day"
        ),
        CheckConstraint(
            "(status = 'awarded') = (awarded_value IS NOT NULL)", name="awarded_has_value"
        ),
        CheckConstraint("awarded_value >= 0", name="awarded_value_not_negative"),
    )


class TenderDeadline(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A date the tender is held to: a site visit, the last day for questions, the submission,
    the opening of the bids. Its owner is reminded of it while the tender is pending."""

    __tablename__ = "tender_deadlines"
    __audit__ = AuditPolicy(DEADLINE)

    tender_id: Mapped[uuid.UUID]
    kind: Mapped[str] = mapped_column(String(20))
    # Needed for `other`: the kind names the rest.
    title: Mapped[str | None] = mapped_column(String(TITLE_MAX_LENGTH))
    due_at: Mapped[datetime]
    remind_minutes_before: Mapped[int | None] = mapped_column(SmallInteger)
    # The time it was last reminded of: one that moves is reminded of again.
    reminded_for: Mapped[datetime | None]

    __table_args__ = (
        same_organization("tender_id", "tenders", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        # The tender's `submission_due_at`, once.
        Index(
            "uq_tender_deadlines_submission",
            "organization_id",
            "tender_id",
            unique=True,
            postgresql_where=text("kind = 'submission'"),
        ),
        Index(None, "organization_id", "tender_id", "due_at"),
        Index(None, "organization_id", "due_at"),
        Index(
            "ix_tender_deadlines_to_remind_of",
            "due_at",
            postgresql_where=text("remind_minutes_before IS NOT NULL"),
        ),
        enum_check("kind", DeadlineKind),
        CheckConstraint("kind <> 'other' OR title IS NOT NULL", name="other_has_title"),
        between("remind_minutes_before", REMINDER_MINUTES),
    )
