"""Contracts and their billing milestones (DATABASE_SCHEMA §17, D-130)."""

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

from app.modules.contracts.enums import ContractStatus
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

CONTRACT: Final = "contracts.contract"
MILESTONE: Final = "contracts.milestone"

MONEY: Final = Numeric(19, 4)
PERCENT: Final = Numeric(5, 2)
TITLE_MAX_LENGTH: Final = 200
TERMS_MAX_LENGTH: Final = 4000
NOTE_MAX_LENGTH: Final = 1000
WARRANTY_MONTHS: Final = (0, 120)
REMIND_DAYS: Final = (0, 90)
MAX_MILESTONES: Final = 50

_SIGNED: Final = "'active', 'completed'"
_APPROVED: Final = "'approved', 'active', 'completed', 'terminated'"


class Contract(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """What a customer agreed to: converted once from an accepted quotation or an awarded tender.
    Its version covers its milestones too: every change to one moves it on."""

    __tablename__ = "contracts"
    __audit__ = AuditPolicy(CONTRACT, redacted=frozenset({"expected_cost"}))

    number: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    customer_id: Mapped[uuid.UUID]
    opportunity_id: Mapped[uuid.UUID | None]
    # Whoever looks after it: the scope of a grant reaches the contracts of the people in it.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # Where it came from: the quotation and its revision, the tender, or both.
    quotation_id: Mapped[uuid.UUID | None]
    revision_no: Mapped[int | None] = mapped_column(SmallInteger)
    tender_id: Mapped[uuid.UUID | None]
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"))
    # Before tax, which invoices add (Phase 7). Amendments change it.
    value: Mapped[Decimal] = mapped_column(MONEY)
    tax_percent: Mapped[Decimal | None] = mapped_column(PERCENT)
    # The quotation's costs: shown with `contracts.financials.view` only.
    expected_cost: Mapped[Decimal | None] = mapped_column(MONEY)
    payment_terms: Mapped[str | None] = mapped_column(Text)
    starts_on: Mapped[date | None]
    ends_on: Mapped[date | None]
    advance_percent: Mapped[Decimal] = mapped_column(PERCENT, server_default="0")
    retention_percent: Mapped[Decimal] = mapped_column(PERCENT, server_default="0")
    warranty_months: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    warranty_remind_days_before: Mapped[int | None] = mapped_column(SmallInteger)
    # From its completion; and the day it was last reminded of.
    warranty_ends_on: Mapped[date | None]
    warranty_reminded_for: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(20), server_default=ContractStatus.DRAFT.value)
    approved_at: Mapped[datetime | None]
    signed_on: Mapped[date | None]
    completed_on: Mapped[date | None]
    terminated_on: Mapped[date | None]
    termination_reason: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("customer_id", "customers"),
        same_organization("tender_id", "tenders"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
        ),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "quotation_id"],
            ["quotations.organization_id", "quotations.customer_id", "quotations.id"],
        ),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        # Each quotation and each tender becomes one contract at most (A6).
        Index(
            "uq_contracts_quotation",
            "organization_id",
            "quotation_id",
            unique=True,
            postgresql_where=text("quotation_id IS NOT NULL"),
        ),
        Index(
            "uq_contracts_tender",
            "organization_id",
            "tender_id",
            unique=True,
            postgresql_where=text("tender_id IS NOT NULL"),
        ),
        Index(None, "organization_id", "customer_id", "opportunity_id"),
        Index(None, "organization_id", "owner_user_id", "status"),
        Index(None, "currency_code"),
        Index(
            "ix_contracts_warranty_to_remind_of",
            "warranty_ends_on",
            postgresql_where=text("warranty_remind_days_before IS NOT NULL"),
        ),
        search_index(),
        enum_check("status", ContractStatus),
        CheckConstraint(
            "quotation_id IS NOT NULL OR tender_id IS NOT NULL", name="converted_from_a_source"
        ),
        CheckConstraint(
            "(quotation_id IS NULL) = (revision_no IS NULL)", name="quotation_has_revision"
        ),
        CheckConstraint("value >= 0", name="value_not_negative"),
        CheckConstraint("expected_cost >= 0", name="expected_cost_not_negative"),
        CheckConstraint("tax_percent BETWEEN 0 AND 100", name="tax_percent_range"),
        CheckConstraint("advance_percent BETWEEN 0 AND 100", name="advance_percent_range"),
        CheckConstraint("retention_percent BETWEEN 0 AND 100", name="retention_percent_range"),
        between("warranty_months", WARRANTY_MONTHS),
        between("warranty_remind_days_before", REMIND_DAYS),
        CheckConstraint(
            f"char_length(payment_terms) <= {TERMS_MAX_LENGTH}", name="payment_terms_length"
        ),
        CheckConstraint("starts_on <= ends_on", name="starts_before_it_ends"),
        CheckConstraint(
            f"(status IN ({_APPROVED})) = (approved_at IS NOT NULL)", name="approved_has_time"
        ),
        CheckConstraint(
            f"status NOT IN ({_SIGNED}) OR signed_on IS NOT NULL", name="signed_has_day"
        ),
        CheckConstraint(
            "(status = 'completed') = (completed_on IS NOT NULL AND warranty_ends_on IS NOT NULL)",
            name="completed_has_days",
        ),
        CheckConstraint(
            "(status = 'terminated') = (terminated_on IS NOT NULL"
            " AND termination_reason IS NOT NULL)",
            name="terminated_has_day_and_reason",
        ),
    )


class ContractMilestone(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A part of the value billed on a day or an event (Workflow A, steps 10 and 11, from Phase 7).
    Together they come to the value before it goes for approval."""

    __tablename__ = "contract_milestones"
    __audit__ = AuditPolicy(MILESTONE)

    contract_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    due_on: Mapped[date | None]
    # The accepted variation that added it (G7).
    variation_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("contract_id", "contracts", ondelete="CASCADE"),
        same_organization("variation_id", "contract_variations"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "contract_id", "position"),
        Index(None, "organization_id", "variation_id"),
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("position > 0", name="position_positive"),
    )
