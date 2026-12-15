"""What lines are counted by besides accounts and cost centers (DATABASE_SCHEMA §14, D-095).

Both belong to records of other modules, such as a project or a customer. The owning module keeps
them up to date through `finance.interface`, so finance has no link up to it (ARCHITECTURE §7).
"""

import uuid
from typing import Final

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.finance.enums import PartnerKind
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check
from app.shared.models.tenant import TenantMixin
from app.shared.services.approvables import ENTITY_TYPE_PATTERN

SOURCE_TYPE_LENGTH: Final = 100


class SourcedRecord(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, VersionMixin):
    """Another module's record, as the ledger knows it."""

    name_en: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    name_ar: Mapped[str | None] = mapped_column(String(200), sort_order=-80)
    # `<module>.<entity>`, such as `projects.project`.
    source_type: Mapped[str] = mapped_column(String(SOURCE_TYPE_LENGTH), sort_order=80)
    source_id: Mapped[uuid.UUID] = mapped_column(sort_order=80)
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )


def _rules() -> tuple[UniqueConstraint | CheckConstraint, ...]:
    return (
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
        CheckConstraint(f"source_type ~ '{ENTITY_TYPE_PATTERN}'", name="source_type_format"),
    )


class AnalyticAccount(SourcedRecord, Base):
    """What a cost or an income is for: a project, a contract, a work order."""

    __tablename__ = "analytic_accounts"
    __audit__ = AuditPolicy("finance.analytic_account")

    code: Mapped[str] = mapped_column(String(50), sort_order=-85)

    __table_args__ = (
        *_rules(),
        UniqueConstraint("organization_id", "source_type", "source_id"),
        Index(None, "organization_id", "code"),
    )


class FinancePartner(SourcedRecord, Base):
    """Who owes or is owed: a customer, a supplier, an employee. A company that is both a customer
    and a supplier is two partners."""

    __tablename__ = "finance_partners"
    __audit__ = AuditPolicy("finance.partner")

    partner_kind: Mapped[str] = mapped_column(String(20), sort_order=-85)

    __table_args__ = (
        *_rules(),
        UniqueConstraint("organization_id", "partner_kind", "source_type", "source_id"),
        enum_check("partner_kind", PartnerKind),
    )
