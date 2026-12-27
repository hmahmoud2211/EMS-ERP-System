"""The milestones of a project (DATABASE_SCHEMA §18, D-136, BUSINESS_WORKFLOWS A10)."""

import uuid
from datetime import date

from sqlalchemy import ForeignKeyConstraint, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.projects.models.projects import NAME_MAX_LENGTH
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import same_organization
from app.shared.models.tenant import TenantMixin


class ProjectMilestone(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A point the project reaches. It may be what one of the contract's payments waits for."""

    __tablename__ = "project_milestones"
    __audit__ = AuditPolicy("projects.milestone")

    project_id: Mapped[uuid.UUID]
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    due_on: Mapped[date]
    reached_on: Mapped[date | None]
    contract_milestone_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("project_id", "projects", ondelete="CASCADE"),
        # An amendment that lowers the contract's value may take the payment off (G7): the project
        # keeps its milestone. PostgreSQL 15 and later clear the one column.
        ForeignKeyConstraint(
            ["organization_id", "contract_milestone_id"],
            ["contract_milestones.organization_id", "contract_milestones.id"],
            ondelete="SET NULL (contract_milestone_id)",
            name="fk_project_milestones_contract_milestone_id",
        ),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "contract_milestone_id"),
        Index(None, "organization_id", "project_id", "due_on"),
    )
