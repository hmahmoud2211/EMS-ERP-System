"""The lists that an organization sets up for its CRM (DATABASE_SCHEMA §17, D-121)."""

from decimal import Decimal
from typing import Any, Final

from sqlalchemy import CheckConstraint, Numeric, SmallInteger, String, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.crm.enums import StageOutcome
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check
from app.shared.models.tenant import TenantMixin

PERCENT: Final = Numeric(5, 2)


class CatalogEntry(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A name to choose from. Out of use, it stays on the records that have it."""

    __abstract__ = True

    name_en: Mapped[str | None] = mapped_column(String(100), sort_order=-80)
    name_ar: Mapped[str | None] = mapped_column(String(100), sort_order=-80)
    active: Mapped[bool] = mapped_column(server_default=true(), sort_order=90)


def catalog_rules() -> tuple[Any, ...]:
    return (
        any_present("name_present", "name_en", "name_ar"),
        UniqueConstraint("organization_id", "name_en"),
        UniqueConstraint("organization_id", "name_ar"),
        UniqueConstraint("organization_id", "id"),
    )


class CustomerSegment(CatalogEntry):
    """What kind of customer it is: a utility, a contractor, a factory."""

    __tablename__ = "customer_segments"
    __audit__ = AuditPolicy("crm.customer_segment")
    __table_args__ = catalog_rules()


class LeadSource(CatalogEntry):
    """Where a lead came from: a referral, an exhibition, the website."""

    __tablename__ = "lead_sources"
    __audit__ = AuditPolicy("crm.lead_source")
    __table_args__ = catalog_rules()


class LostReason(CatalogEntry):
    """Why an opportunity was lost: the price, a competitor, a cancelled project."""

    __tablename__ = "lost_reasons"
    __audit__ = AuditPolicy("crm.lost_reason")
    __table_args__ = catalog_rules()


class PipelineStage(CatalogEntry):
    """A step of the pipeline. The organization names its steps and puts them in order; the outcome
    says what each means to the system, and never changes (D-034)."""

    __tablename__ = "pipeline_stages"
    __audit__ = AuditPolicy("crm.pipeline_stage")

    outcome: Mapped[str] = mapped_column(String(10))
    position: Mapped[int] = mapped_column(SmallInteger)
    # How likely an opportunity is won once it gets here, in percent, until somebody knows better.
    probability: Mapped[Decimal] = mapped_column(PERCENT)

    __table_args__ = (
        *catalog_rules(),
        # What an opportunity refers to, so that its own outcome is always its stage's.
        UniqueConstraint("organization_id", "id", "outcome"),
        enum_check("outcome", StageOutcome),
        CheckConstraint(
            "CASE outcome WHEN 'won' THEN probability = 100 WHEN 'lost' THEN probability = 0 "
            "ELSE probability BETWEEN 0 AND 100 END",
            name="probability_of_outcome",
        ),
    )
