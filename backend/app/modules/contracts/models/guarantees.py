"""A contract's bank guarantees (DATABASE_SCHEMA §17, D-130)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.contracts.enums import GuaranteeKind, GuaranteeStatus
from app.modules.contracts.models.contracts import MONEY, NOTE_MAX_LENGTH, REMIND_DAYS
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

GUARANTEE: Final = "contracts.guarantee"

ISSUER_MAX_LENGTH: Final = 200
REFERENCE_MAX_LENGTH: Final = 100


class ContractGuarantee(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A bank's guarantee given to the customer for the contract: for the advance payment, its
    performance, the retention, or the warranty. Its owner is reminded before it expires."""

    __tablename__ = "contract_guarantees"
    __audit__ = AuditPolicy(GUARANTEE)

    contract_id: Mapped[uuid.UUID]
    kind: Mapped[str] = mapped_column(String(20))
    issuer: Mapped[str] = mapped_column(String(ISSUER_MAX_LENGTH))
    reference: Mapped[str | None] = mapped_column(String(REFERENCE_MAX_LENGTH))
    amount: Mapped[Decimal] = mapped_column(MONEY)
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"))
    issued_on: Mapped[date | None]
    # None: until it is given back.
    expires_on: Mapped[date | None]
    remind_days_before: Mapped[int | None] = mapped_column(SmallInteger)
    # The day it was last reminded of: one moved since is reminded of again.
    reminded_for: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(20), server_default=GuaranteeStatus.ACTIVE.value)
    released_on: Mapped[date | None]
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("contract_id", "contracts", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "contract_id"),
        Index(None, "currency_code"),
        Index(
            "ix_contract_guarantees_to_remind_of",
            "expires_on",
            postgresql_where=text("remind_days_before IS NOT NULL AND status = 'active'"),
        ),
        enum_check("kind", GuaranteeKind),
        enum_check("status", GuaranteeStatus),
        between("remind_days_before", REMIND_DAYS),
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("issued_on <= expires_on", name="issued_before_it_expires"),
        CheckConstraint(
            "remind_days_before IS NULL OR expires_on IS NOT NULL", name="reminder_needs_expiry"
        ),
        CheckConstraint(
            "(status = 'released') = (released_on IS NOT NULL)", name="released_has_day"
        ),
    )
