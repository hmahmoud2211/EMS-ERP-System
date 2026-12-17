"""Opportunities and their way through the pipeline (DATABASE_SCHEMA §17, D-122)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.crm.enums import StageOutcome
from app.modules.crm.models.catalogs import PERCENT
from app.modules.crm.models.customers import NOTES_MAX_LENGTH
from app.modules.crm.models.leads import MONEY, value_rules
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization, search_column, search_index
from app.shared.models.tenant import TenantMixin

OPPORTUNITY: Final = "crm.opportunity"


class Opportunity(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Something a customer may buy."""

    __tablename__ = "opportunities"
    __audit__ = AuditPolicy(OPPORTUNITY)

    number: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    customer_id: Mapped[uuid.UUID]
    contact_id: Mapped[uuid.UUID | None]
    # The sales representative.
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    stage_id: Mapped[uuid.UUID]
    # Its stage's: the database keeps the two together.
    outcome: Mapped[str] = mapped_column(String(10))
    # In percent: the stage's, until somebody knows better.
    probability: Mapped[Decimal] = mapped_column(PERCENT)
    estimated_value: Mapped[Decimal | None] = mapped_column(MONEY)
    currency_code: Mapped[str | None] = mapped_column(ForeignKey("currencies.code"))
    expected_close_on: Mapped[date | None]
    source_id: Mapped[uuid.UUID | None]
    # The lead it came from: one lead makes one opportunity (BUSINESS_WORKFLOWS, A1).
    lead_id: Mapped[uuid.UUID | None]
    description: Mapped[str | None] = mapped_column(Text)
    lost_reason_id: Mapped[uuid.UUID | None]
    closed_at: Mapped[datetime | None]
    search_text: Mapped[str] = search_column("number", "title")

    __table_args__ = (
        same_organization("customer_id", "customers"),
        ForeignKeyConstraint(
            ["organization_id", "customer_id", "contact_id"],
            [
                "customer_contacts.organization_id",
                "customer_contacts.customer_id",
                "customer_contacts.id",
            ],
        ),
        ForeignKeyConstraint(
            ["organization_id", "stage_id", "outcome"],
            [
                "pipeline_stages.organization_id",
                "pipeline_stages.id",
                "pipeline_stages.outcome",
            ],
        ),
        same_organization("source_id", "lead_sources"),
        same_organization("lead_id", "leads"),
        same_organization("lost_reason_id", "lost_reasons"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "lead_id"),
        UniqueConstraint("organization_id", "id"),
        # What an activity refers to, so that its customer is always its opportunity's.
        UniqueConstraint("organization_id", "customer_id", "id"),
        Index(None, "organization_id", "stage_id", "expected_close_on"),
        Index(None, "organization_id", "owner_user_id", "outcome"),
        Index(None, "organization_id", "customer_id", "contact_id"),
        Index(None, "organization_id", "source_id"),
        Index(None, "organization_id", "lost_reason_id"),
        search_index(),
        enum_check("outcome", StageOutcome),
        CheckConstraint("probability BETWEEN 0 AND 100", name="probability_range"),
        CheckConstraint(
            "(outcome = 'lost') = (lost_reason_id IS NOT NULL)", name="lost_has_reason"
        ),
        CheckConstraint("(outcome = 'open') = (closed_at IS NULL)", name="closed_has_time"),
        CheckConstraint(
            f"char_length(description) <= {NOTES_MAX_LENGTH}", name="description_length"
        ),
        *value_rules(),
    )


class OpportunityStageChange(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One step on its way: added to, never changed."""

    __tablename__ = "opportunity_stage_changes"

    opportunity_id: Mapped[uuid.UUID]
    # None for the stage it started at.
    from_stage_id: Mapped[uuid.UUID | None]
    to_stage_id: Mapped[uuid.UUID]
    note: Mapped[str | None] = mapped_column(String(1000))

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        same_organization("opportunity_id", "opportunities", ondelete="CASCADE"),
        same_organization("from_stage_id", "pipeline_stages"),
        same_organization("to_stage_id", "pipeline_stages"),
        Index(None, "organization_id", "opportunity_id", "created_at"),
        Index(None, "organization_id", "from_stage_id"),
        Index(None, "organization_id", "to_stage_id"),
        CheckConstraint("from_stage_id <> to_stage_id", name="another_stage"),
    )
