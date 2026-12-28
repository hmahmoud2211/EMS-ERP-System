"""The budget of a project, by cost type, in revisions (DATABASE_SCHEMA §18, D-137)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.projects.enums import CostType, ProjectBudgetStatus
from app.modules.projects.models.projects import NAME_MAX_LENGTH, REASON_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# The entity type of a revision, for its approval.
PROJECT_BUDGET: Final = "projects.budget"
AMOUNT: Final = Numeric(19, 4)


class ProjectBudget(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """One revision. The last one approved is the project's budget; those before it are kept."""

    __tablename__ = "project_budgets"
    __audit__ = AuditPolicy(PROJECT_BUDGET)

    project_id: Mapped[uuid.UUID]
    revision_no: Mapped[int] = mapped_column(SmallInteger)
    # Why the budget changes.
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    # The organization's base currency, as the ledger's.
    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    # Its lines' amounts.
    total: Mapped[Decimal] = mapped_column(AMOUNT)
    status: Mapped[str] = mapped_column(String(20), server_default=ProjectBudgetStatus.DRAFT.value)
    submitted_at: Mapped[datetime | None]
    approved_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("project_id", "projects", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "project_id", "revision_no"),
        # One stands, and one at a time is prepared.
        Index(
            "uq_project_budgets_approved",
            "organization_id",
            "project_id",
            unique=True,
            postgresql_where=text("status = 'approved'"),
        ),
        Index(
            "uq_project_budgets_open",
            "organization_id",
            "project_id",
            unique=True,
            postgresql_where=text("status IN ('draft', 'in_review', 'returned')"),
        ),
        enum_check("status", ProjectBudgetStatus),
        CheckConstraint("revision_no > 0", name="revision_no_positive"),
        CheckConstraint("total > 0", name="total_positive"),
        CheckConstraint(
            "(status IN ('approved', 'superseded')) = (approved_at IS NOT NULL)",
            name="approved_has_time",
        ),
        CheckConstraint("status = 'draft' OR submitted_at IS NOT NULL", name="submitted_has_time"),
    )


class ProjectBudgetLine(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "project_budget_lines"
    __audit__ = AuditPolicy("projects.budget_line")

    budget_id: Mapped[uuid.UUID]
    position: Mapped[int] = mapped_column(SmallInteger)
    cost_type: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(String(NAME_MAX_LENGTH))
    amount: Mapped[Decimal] = mapped_column(AMOUNT)

    __table_args__ = (
        same_organization(
            "budget_id",
            "project_budgets",
            ondelete="CASCADE",
            name="fk_project_budget_lines_budget_id_project_budgets",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "budget_id", "position"),
        enum_check("cost_type", CostType),
        CheckConstraint("position > 0", name="position_positive"),
        CheckConstraint("amount > 0", name="amount_positive"),
    )
