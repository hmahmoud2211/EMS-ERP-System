"""The employee record (DATABASE_SCHEMA §3): placement, reporting line, and status.

Links to the structure and to the manager are composite foreign keys on `(organization_id, <id>)`,
so an employee can't be placed in, or report to, another organization (D-054). The structure
models are imported for read-only summaries only; `organizations` owns them.
"""

import uuid
from datetime import date

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship, remote

from app.modules.employees.enums import EmployeeStatus
from app.modules.organizations.interface import Branch, Department, JobPosition, Team
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin


class Employee(TenantMixin, UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "employees"
    __audit__ = AuditPolicy("employees.employee")

    employee_code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    full_name_en: Mapped[str | None] = mapped_column(String(200))
    full_name_ar: Mapped[str | None] = mapped_column(String(200))
    work_email: Mapped[str | None] = mapped_column(String(254))
    work_phone: Mapped[str | None] = mapped_column(String(30))
    branch_id: Mapped[uuid.UUID]
    department_id: Mapped[uuid.UUID]
    team_id: Mapped[uuid.UUID | None]
    job_position_id: Mapped[uuid.UUID | None]
    manager_employee_id: Mapped[uuid.UUID | None]
    # The person's sign-in account (D-062): an internal user, at most one employee per organization.
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    # A file of this record (D-092), which the directory shows.
    photo_file_id: Mapped[uuid.UUID | None]
    is_department_head: Mapped[bool] = mapped_column(server_default=false())
    is_team_lead: Mapped[bool] = mapped_column(server_default=false())
    # What the directory shows of them, so never their code.
    search_text: Mapped[str] = search_column("full_name_en", "full_name_ar", "work_email")
    joined_on: Mapped[date]
    left_on: Mapped[date | None]
    status: Mapped[str] = mapped_column(
        String(20), server_default=EmployeeStatus.ACTIVE.value, sort_order=90
    )

    branch: Mapped[Branch] = relationship(
        primaryjoin=lambda: Branch.id == foreign(Employee.branch_id), viewonly=True, lazy="raise"
    )
    department: Mapped[Department] = relationship(
        primaryjoin=lambda: Department.id == foreign(Employee.department_id),
        viewonly=True,
        lazy="raise",
    )
    team: Mapped[Team | None] = relationship(
        primaryjoin=lambda: Team.id == foreign(Employee.team_id), viewonly=True, lazy="raise"
    )
    job_position: Mapped[JobPosition | None] = relationship(
        primaryjoin=lambda: JobPosition.id == foreign(Employee.job_position_id),
        viewonly=True,
        lazy="raise",
    )
    manager: Mapped[Employee | None] = relationship(
        primaryjoin=lambda: remote(Employee.id) == foreign(Employee.manager_employee_id),
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        same_organization("branch_id", "branches"),
        same_organization("department_id", "departments"),
        same_organization("team_id", "teams"),
        same_organization("job_position_id", "job_positions"),
        same_organization("manager_employee_id", "employees"),
        same_organization("photo_file_id", "stored_files"),
        # Employee codes are unique across the deployment (A-010, Q-011).
        UniqueConstraint("employee_code"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "user_id"),
        UniqueConstraint("photo_file_id"),
        search_index(),
        Index(
            "uq_employees_department_head",
            "department_id",
            unique=True,
            postgresql_where=text("is_department_head AND status = 'active'"),
        ),
        Index(
            "uq_employees_team_lead",
            "team_id",
            unique=True,
            postgresql_where=text("is_team_lead AND status = 'active'"),
        ),
        Index(None, "organization_id", "branch_id"),
        Index(None, "organization_id", "department_id"),
        Index(None, "organization_id", "team_id"),
        Index(None, "organization_id", "job_position_id"),
        Index(None, "organization_id", "manager_employee_id"),
        Index(None, "user_id"),
        CheckConstraint("manager_employee_id <> id", name="not_self_manager"),
        CheckConstraint("NOT is_team_lead OR team_id IS NOT NULL", name="team_lead_has_team"),
        CheckConstraint("(status = 'left') = (left_on IS NOT NULL)", name="left_on_matches_status"),
        CheckConstraint("left_on IS NULL OR left_on >= joined_on", name="left_after_joined"),
        enum_check("status", EmployeeStatus),
        any_present("name_present", "full_name_en", "full_name_ar"),
    )
