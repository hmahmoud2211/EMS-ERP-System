"""Organization structure tables (DATABASE_SCHEMA §3).

References between structure records are composite foreign keys on `(organization_id, <id>)`, so
the database rejects a link into another organization even if a service check is missed.
Relationships are read-only summaries loaded explicitly (`lazy="raise"`), so there is no N+1.
"""

import uuid

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.modules.organizations.enums import OrganizationLocale, RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check
from app.shared.models.reference import Country, Currency
from app.shared.models.tenant import TenantMixin

__all__ = [
    "Branch",
    "CostCenter",
    "Country",
    "Currency",
    "Department",
    "JobPosition",
    "Organization",
    "Team",
]


class StructureRecord(UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, VersionMixin):
    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )


class TenantStructureRecord(TenantMixin, StructureRecord):
    """A structure record that belongs to one organization: branch, department, team, position, or
    cost center."""


def _tenant_keys() -> tuple[UniqueConstraint, UniqueConstraint]:
    """Codes are unique per organization; (organization_id, id) is the composite-FK target."""
    return UniqueConstraint("organization_id", "code"), UniqueConstraint("organization_id", "id")


class Organization(StructureRecord, Base):
    """A company or legal entity of the EMS group (D-013)."""

    __tablename__ = "organizations"
    __audit__ = AuditPolicy("organizations.organization", organization="id")

    legal_name_en: Mapped[str | None] = mapped_column(String(200))
    legal_name_ar: Mapped[str | None] = mapped_column(String(200))
    trade_name_en: Mapped[str | None] = mapped_column(String(200))
    trade_name_ar: Mapped[str | None] = mapped_column(String(200))
    tax_registration_no: Mapped[str | None] = mapped_column(String(50))
    commercial_registration_no: Mapped[str | None] = mapped_column(String(50))
    country_code: Mapped[str] = mapped_column(CHAR(2), ForeignKey("countries.code"))
    base_currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    timezone: Mapped[str] = mapped_column(String(64))
    default_locale: Mapped[str] = mapped_column(String(2))
    fiscal_year_start_month: Mapped[int] = mapped_column(SmallInteger)
    parent_organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )

    parent_organization: Mapped[Organization | None] = relationship(
        primaryjoin="remote(Organization.id) == foreign(Organization.parent_organization_id)",
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        UniqueConstraint("code"),
        enum_check("status", RecordStatus),
        enum_check("default_locale", OrganizationLocale),
        any_present("legal_name_present", "legal_name_en", "legal_name_ar"),
        CheckConstraint("fiscal_year_start_month BETWEEN 1 AND 12", name="fiscal_month_range"),
        CheckConstraint("parent_organization_id <> id", name="not_own_parent"),
    )


class Branch(TenantStructureRecord, Base):
    __tablename__ = "branches"
    __audit__ = AuditPolicy("organizations.branch")

    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    address_line: Mapped[str | None] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    country_code: Mapped[str] = mapped_column(CHAR(2), ForeignKey("countries.code"))
    phone: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(254))
    is_headquarters: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        *_tenant_keys(),
        Index(
            "uq_branches_headquarters",
            "organization_id",
            unique=True,
            postgresql_where=text("is_headquarters"),
        ),
        enum_check("status", RecordStatus),
        any_present("name_present", "name_en", "name_ar"),
    )


class CostCenter(TenantStructureRecord, Base):
    """Where costs are counted, whatever the department (ACCOUNTING_RULES I-9). A tree, for
    subtotals, like the departments."""

    __tablename__ = "cost_centers"
    __audit__ = AuditPolicy("organizations.cost_center")

    parent_id: Mapped[uuid.UUID | None]
    path: Mapped[str] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))

    parent: Mapped[CostCenter | None] = relationship(
        primaryjoin="remote(CostCenter.id) == foreign(CostCenter.parent_id)",
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "parent_id"], ["cost_centers.organization_id", "cost_centers.id"]
        ),
        *_tenant_keys(),
        Index("ix_cost_centers_path", "path", postgresql_ops={"path": "text_pattern_ops"}),
        Index(None, "organization_id", "parent_id"),
        CheckConstraint("parent_id <> id", name="not_own_parent"),
        enum_check("status", RecordStatus),
        any_present("name_present", "name_en", "name_ar"),
    )


class Department(TenantStructureRecord, Base):
    """A node of the department tree. `path` lists the ids from the root: `/<id>/<id>/`."""

    __tablename__ = "departments"
    __audit__ = AuditPolicy("organizations.department")

    branch_id: Mapped[uuid.UUID | None]
    parent_id: Mapped[uuid.UUID | None]
    # Where its costs go, unless a document names another.
    cost_center_id: Mapped[uuid.UUID | None]
    path: Mapped[str] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))

    branch: Mapped[Branch | None] = relationship(
        primaryjoin="Branch.id == foreign(Department.branch_id)", viewonly=True, lazy="raise"
    )
    parent: Mapped[Department | None] = relationship(
        primaryjoin="remote(Department.id) == foreign(Department.parent_id)",
        viewonly=True,
        lazy="raise",
    )
    cost_center: Mapped[CostCenter | None] = relationship(
        primaryjoin="CostCenter.id == foreign(Department.cost_center_id)",
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "branch_id"], ["branches.organization_id", "branches.id"]
        ),
        ForeignKeyConstraint(
            ["organization_id", "parent_id"], ["departments.organization_id", "departments.id"]
        ),
        ForeignKeyConstraint(
            ["organization_id", "cost_center_id"],
            ["cost_centers.organization_id", "cost_centers.id"],
        ),
        *_tenant_keys(),
        Index("ix_departments_path", "path", postgresql_ops={"path": "text_pattern_ops"}),
        Index(None, "organization_id", "parent_id"),
        Index(None, "organization_id", "branch_id"),
        Index(None, "organization_id", "cost_center_id"),
        CheckConstraint("parent_id <> id", name="not_own_parent"),
        enum_check("status", RecordStatus),
        any_present("name_present", "name_en", "name_ar"),
    )


class Team(TenantStructureRecord, Base):
    __tablename__ = "teams"
    __audit__ = AuditPolicy("organizations.team")

    department_id: Mapped[uuid.UUID]
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))

    department: Mapped[Department] = relationship(
        primaryjoin="Department.id == foreign(Team.department_id)", viewonly=True, lazy="raise"
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "department_id"], ["departments.organization_id", "departments.id"]
        ),
        *_tenant_keys(),
        Index(None, "organization_id", "department_id"),
        enum_check("status", RecordStatus),
        any_present("name_present", "name_en", "name_ar"),
    )


class JobPosition(TenantStructureRecord, Base):
    __tablename__ = "job_positions"
    __audit__ = AuditPolicy("organizations.job_position")

    department_id: Mapped[uuid.UUID | None]
    title_en: Mapped[str | None] = mapped_column(String(200))
    title_ar: Mapped[str | None] = mapped_column(String(200))
    grade: Mapped[str | None] = mapped_column(String(20))

    department: Mapped[Department | None] = relationship(
        primaryjoin="Department.id == foreign(JobPosition.department_id)",
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "department_id"], ["departments.organization_id", "departments.id"]
        ),
        *_tenant_keys(),
        Index(None, "organization_id", "department_id"),
        enum_check("status", RecordStatus),
        any_present("title_present", "title_en", "title_ar"),
    )
