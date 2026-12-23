"""Variation orders and the amendments they make (DATABASE_SCHEMA §17, Workflow G, D-130)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import CheckConstraint, Index, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.contracts.enums import VariationStatus
from app.modules.contracts.models.contracts import MONEY, NOTE_MAX_LENGTH, TITLE_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

VARIATION: Final = "contracts.variation"
AMENDMENT: Final = "contracts.amendment"

DESCRIPTION_MAX_LENGTH: Final = 4000
EXTENSION_DAYS: Final = (0, 3650)


class ContractVariation(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A change of an active contract's value or end, approved inside, then by the customer."""

    __tablename__ = "contract_variations"
    __audit__ = AuditPolicy(VARIATION, redacted=frozenset({"cost_estimate"}))

    contract_id: Mapped[uuid.UUID]
    variation_no: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    # What it adds to the value, or takes off it (negative).
    amount: Mapped[Decimal] = mapped_column(MONEY)
    extension_days: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    # What it costs the organization (G2): with `contracts.financials.view` only.
    cost_estimate: Mapped[Decimal | None] = mapped_column(MONEY)
    # When the milestone it adds is due, if it adds to the value.
    bill_on: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(20), server_default=VariationStatus.DRAFT.value)
    submitted_at: Mapped[datetime | None]
    approved_at: Mapped[datetime | None]
    answered_on: Mapped[date | None]
    answer_note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("contract_id", "contracts", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "contract_id", "variation_no"),
        Index(None, "organization_id", "contract_id", "status"),
        enum_check("status", VariationStatus),
        between("extension_days", EXTENSION_DAYS),
        CheckConstraint("cost_estimate >= 0", name="cost_estimate_not_negative"),
        CheckConstraint("amount <> 0 OR extension_days > 0", name="changes_something"),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
        CheckConstraint(
            "(status IN ('accepted', 'declined')) = (answered_on IS NOT NULL)",
            name="answered_has_day",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'accepted', 'declined') OR approved_at IS NOT NULL",
            name="approved_has_time",
        ),
    )


class ContractAmendment(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """What an accepted variation changed (G5). Written once, never changed."""

    __tablename__ = "contract_amendments"
    __audit__ = AuditPolicy(AMENDMENT)

    contract_id: Mapped[uuid.UUID]
    amendment_no: Mapped[int] = mapped_column(SmallInteger)
    variation_id: Mapped[uuid.UUID]
    value_before: Mapped[Decimal] = mapped_column(MONEY)
    value_after: Mapped[Decimal] = mapped_column(MONEY)
    ends_on_before: Mapped[date | None]
    ends_on_after: Mapped[date | None]
    made_on: Mapped[date]

    __table_args__ = (
        same_organization("contract_id", "contracts", ondelete="CASCADE"),
        same_organization("variation_id", "contract_variations"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "contract_id", "amendment_no"),
        # One amendment for each variation.
        UniqueConstraint("organization_id", "variation_id"),
        CheckConstraint("value_after >= 0", name="value_after_not_negative"),
    )
