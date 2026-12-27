"""Projects, their types, and who works on them (DATABASE_SCHEMA §18, D-135)."""

import uuid
from datetime import date
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.organizations.interface import RecordStatus
from app.modules.projects.enums import ProjectPriority, ProjectStatus
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of a project, for its number, its search results, its documents, and the
# ledger's analytic account.
PROJECT: Final = "projects.project"

NAME_MAX_LENGTH: Final = 200
LOCATION_MAX_LENGTH: Final = 300
DESCRIPTION_MAX_LENGTH: Final = 4000
REASON_MAX_LENGTH: Final = 1000
ROLE_MAX_LENGTH: Final = 100
COMPLETION: Final = (0, 100)
MAX_MEMBERS: Final = 200


class ProjectCategory(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """What kind of work a project is. An organization starts with those of requirements §13."""

    __tablename__ = "project_categories"
    __audit__ = AuditPolicy("projects.category")

    code: Mapped[str] = mapped_column(String(20))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


class Project(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """What carries out a signed contract. The customer is the contract's; the value isn't copied,
    since amendments change it."""

    __tablename__ = "projects"
    __audit__ = AuditPolicy(PROJECT)

    number: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    contract_id: Mapped[uuid.UUID]
    customer_id: Mapped[uuid.UUID]
    category_id: Mapped[uuid.UUID]
    manager_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # Whose work it is: the scope of a grant reaches the projects of its departments and branches.
    department_id: Mapped[uuid.UUID]
    branch_id: Mapped[uuid.UUID | None]
    location: Mapped[str | None] = mapped_column(String(LOCATION_MAX_LENGTH))
    priority: Mapped[str] = mapped_column(String(20), server_default=ProjectPriority.NORMAL.value)
    # As planned.
    starts_on: Mapped[date | None]
    due_on: Mapped[date | None]
    completion_percent: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    status: Mapped[str] = mapped_column(String(20), server_default=ProjectStatus.PLANNING.value)
    # As it happened.
    started_on: Mapped[date | None]
    completed_on: Mapped[date | None]
    closed_on: Mapped[date | None]
    cancelled_on: Mapped[date | None]
    # Why it is on hold, or was cancelled.
    status_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    # What the ledger counts its costs and income by.
    analytic_account_id: Mapped[uuid.UUID]
    search_text: Mapped[str] = search_column("number", "name", "location")

    __table_args__ = (
        same_organization("contract_id", "contracts"),
        same_organization("customer_id", "customers"),
        same_organization("category_id", "project_categories"),
        same_organization("department_id", "departments"),
        same_organization("branch_id", "branches"),
        same_organization(
            "analytic_account_id",
            "analytic_accounts",
            name="fk_projects_analytic_account_id_analytic_accounts",
        ),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        # One project for each contract (A8, Q-025).
        UniqueConstraint("organization_id", "contract_id"),
        Index(None, "organization_id", "manager_user_id", "status"),
        Index(None, "organization_id", "status", "due_on"),
        Index(None, "organization_id", "customer_id"),
        Index(None, "organization_id", "category_id"),
        Index(None, "organization_id", "department_id"),
        Index(None, "organization_id", "branch_id"),
        search_index(),
        enum_check("status", ProjectStatus),
        enum_check("priority", ProjectPriority),
        between("completion_percent", COMPLETION),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
        CheckConstraint("starts_on <= due_on", name="starts_before_it_is_due"),
        CheckConstraint(
            "status NOT IN ('active', 'on_hold', 'completed', 'closed') OR started_on IS NOT NULL",
            name="started_has_day",
        ),
        CheckConstraint(
            "(status IN ('completed', 'closed')) = (completed_on IS NOT NULL)",
            name="completed_has_day",
        ),
        CheckConstraint(
            "status NOT IN ('completed', 'closed') OR completion_percent = 100",
            name="completed_is_whole",
        ),
        CheckConstraint("(status = 'closed') = (closed_on IS NOT NULL)", name="closed_has_day"),
        CheckConstraint(
            "(status = 'cancelled') = (cancelled_on IS NOT NULL)", name="cancelled_has_day"
        ),
        CheckConstraint(
            "(status IN ('on_hold', 'cancelled')) = (status_reason IS NOT NULL)",
            name="stopped_has_reason",
        ),
    )


class ProjectMember(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """An employee who works on the project, and sees it if they have an account."""

    __tablename__ = "project_members"
    __audit__ = AuditPolicy("projects.member")

    project_id: Mapped[uuid.UUID]
    employee_id: Mapped[uuid.UUID]
    # What they do there, in the project's own words.
    role: Mapped[str | None] = mapped_column(String(ROLE_MAX_LENGTH))

    __table_args__ = (
        same_organization("project_id", "projects", ondelete="CASCADE"),
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "project_id", "employee_id"),
        Index(None, "organization_id", "employee_id"),
    )
