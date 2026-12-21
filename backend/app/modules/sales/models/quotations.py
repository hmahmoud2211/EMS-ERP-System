"""Quotations and their revisions (DATABASE_SCHEMA §17, D-126)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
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

from app.modules.sales.enums import WORKING, RevisionStatus
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization, search_column, search_index
from app.shared.models.tenant import TenantMixin

QUOTATION: Final = "sales.quotation"
REVISION: Final = "sales.quotation_revision"

MONEY: Final = Numeric(19, 4)
PERCENT: Final = Numeric(5, 2)
TITLE_MAX_LENGTH: Final = 200
TERMS_MAX_LENGTH: Final = 2000
NOTES_MAX_LENGTH: Final = 4000
ANSWER_MAX_LENGTH: Final = 1000

# Those in which the revision went to the customer. A superseded one may have gone too.
_SENT: Final = ("sent", "accepted", "declined", "expired")
_ANSWERED: Final = ("accepted", "declined")


def _listed(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


class Quotation(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """An offer to a customer, in revisions. Its version covers its revisions and their bills of
    quantities: every change to any of them moves it on."""

    __tablename__ = "quotations"
    __audit__ = AuditPolicy(QUOTATION)

    number: Mapped[str] = mapped_column(String(40))
    customer_id: Mapped[uuid.UUID]
    # The opportunity it is for: one of the customer's.
    opportunity_id: Mapped[uuid.UUID | None]
    # Whoever prepares it: the scope of a grant reaches the quotations of the people in it.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # The current revision's, kept with the quotation for its lists and search.
    revision_no: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    status: Mapped[str] = mapped_column(String(20))
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("customer_id", "customers"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            [
                "opportunities.organization_id",
                "opportunities.customer_id",
                "opportunities.id",
            ],
        ),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        # A tender's commercial offer refers to it with the customer, so it is the issuer's.
        UniqueConstraint("organization_id", "customer_id", "id"),
        Index(None, "organization_id", "customer_id", "opportunity_id"),
        Index(None, "organization_id", "owner_user_id", "status"),
        search_index(),
        enum_check("status", RevisionStatus),
        CheckConstraint("revision_no >= 1", name="revision_no_positive"),
    )


class QuotationRevision(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """What the customer is offered, as it was at each step. Once it leaves the draft, only its
    status and the dates of what happened to it change."""

    __tablename__ = "quotation_revisions"
    # Its costs, as a line's, never reach the trail (D-126).
    __audit__ = AuditPolicy(REVISION, redacted=frozenset({"cost_total"}))

    quotation_id: Mapped[uuid.UUID]
    revision_no: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    # Whom it is addressed to at the customer.
    contact_id: Mapped[uuid.UUID | None]
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"))
    valid_until: Mapped[date | None]
    # One or the other, or neither.
    discount_percent: Mapped[Decimal | None] = mapped_column(PERCENT)
    discount_amount: Mapped[Decimal | None] = mapped_column(MONEY)
    # Entered by whoever prepares it: the system proposes no rate (Q-004).
    tax_percent: Mapped[Decimal | None] = mapped_column(PERCENT)
    payment_terms: Mapped[str | None] = mapped_column(Text)
    delivery_terms: Mapped[str | None] = mapped_column(Text)
    # The scope, what it leaves out, and anything else the customer reads.
    notes: Mapped[str | None] = mapped_column(Text)
    # Computed by the service whenever a line or the terms change (ACCOUNTING_RULES §9).
    subtotal: Mapped[Decimal] = mapped_column(MONEY, server_default="0")
    discount_total: Mapped[Decimal] = mapped_column(MONEY, server_default="0")
    tax_total: Mapped[Decimal] = mapped_column(MONEY, server_default="0")
    total: Mapped[Decimal] = mapped_column(MONEY, server_default="0")
    # Of the lines with a cost: never in what the customer receives.
    cost_total: Mapped[Decimal] = mapped_column(MONEY, server_default="0")
    submitted_at: Mapped[datetime | None]
    approved_at: Mapped[datetime | None]
    sent_on: Mapped[date | None]
    answered_on: Mapped[date | None]
    # Why the customer declined, or what they said on accepting.
    answer_note: Mapped[str | None] = mapped_column(String(ANSWER_MAX_LENGTH))

    __table_args__ = (
        same_organization("quotation_id", "quotations", ondelete="CASCADE"),
        same_organization("contact_id", "customer_contacts"),
        UniqueConstraint("organization_id", "quotation_id", "revision_no"),
        UniqueConstraint("organization_id", "id"),
        # The bill of quantities refers to it with the revision, so a line stays in its section.
        UniqueConstraint("organization_id", "id", "quotation_id"),
        # One revision of a quotation at most is being worked on.
        Index(
            "uq_quotation_revisions_working",
            "organization_id",
            "quotation_id",
            unique=True,
            postgresql_where=text(f"status IN ({_listed(tuple(sorted(WORKING)))})"),
        ),
        Index(None, "status", "valid_until"),
        Index(None, "organization_id", "contact_id"),
        Index(None, "currency_code"),
        enum_check("status", RevisionStatus),
        CheckConstraint("revision_no >= 1", name="revision_no_positive"),
        CheckConstraint("discount_percent IS NULL OR discount_amount IS NULL", name="one_discount"),
        CheckConstraint("discount_percent BETWEEN 0 AND 100", name="discount_percent_range"),
        CheckConstraint("discount_amount >= 0", name="discount_amount_not_negative"),
        CheckConstraint("tax_percent BETWEEN 0 AND 100", name="tax_percent_range"),
        CheckConstraint(
            f"char_length(payment_terms) <= {TERMS_MAX_LENGTH}", name="payment_terms_length"
        ),
        CheckConstraint(
            f"char_length(delivery_terms) <= {TERMS_MAX_LENGTH}", name="delivery_terms_length"
        ),
        CheckConstraint(f"char_length(notes) <= {NOTES_MAX_LENGTH}", name="notes_length"),
        CheckConstraint(
            f"status NOT IN ({_listed(_SENT)}) OR sent_on IS NOT NULL", name="sent_has_day"
        ),
        CheckConstraint(
            f"sent_on IS NULL OR status IN ({_listed((*_SENT, 'superseded'))})",
            name="unsent_has_no_day",
        ),
        CheckConstraint(
            f"(status IN ({_listed(_ANSWERED)})) = (answered_on IS NOT NULL)",
            name="answered_has_day",
        ),
        CheckConstraint("answered_on >= sent_on", name="answered_after_sent"),
        CheckConstraint(
            "subtotal >= 0 AND discount_total <= subtotal AND discount_total >= 0"
            " AND tax_total >= 0 AND total >= 0 AND cost_total >= 0",
            name="totals_not_negative",
        ),
    )
