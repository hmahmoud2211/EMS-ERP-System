"""What an employee brings with them: qualifications, certificates, experience, and skills
(DATABASE_SCHEMA §15, D-101). Part of the everyday record, unlike the personal details."""

import uuid
from datetime import date
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship

from app.modules.employees.enums import QualificationLevel, SkillKind, SkillLevel
from app.modules.employees.models.papers import PapersMixin
from app.modules.employees.models.reminders import REMIND_DAYS_RANGE, RemindersMixin
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

COMPLETED_YEARS: Final = (1950, 2100)
SUMMARY_MAX_LENGTH: Final = 1000


class Qualification(
    UuidPrimaryKeyMixin,
    TenantMixin,
    PapersMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    """A degree, or another qualification that doesn't expire."""

    __tablename__ = "employee_qualifications"
    __audit__ = AuditPolicy("employees.qualification")

    employee_id: Mapped[uuid.UUID]
    level: Mapped[str] = mapped_column(String(20))
    # As on the paper, such as "BSc in Electrical Engineering".
    title: Mapped[str] = mapped_column(String(200))
    institution: Mapped[str | None] = mapped_column(String(200))
    completed_year: Mapped[int | None] = mapped_column(SmallInteger)

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        enum_check("level", QualificationLevel),
        between("completed_year", COMPLETED_YEARS),
    )


class Certification(
    UuidPrimaryKeyMixin,
    TenantMixin,
    PapersMixin,
    RemindersMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    """A professional or safety certificate. One that expires is reminded of."""

    __tablename__ = "employee_certifications"
    # The job's own bookkeeping isn't a change of the certificate.
    __audit__ = AuditPolicy("employees.certification", ignored=frozenset({"reminded_for"}))

    employee_id: Mapped[uuid.UUID]
    name: Mapped[str] = mapped_column(String(200))
    issuer: Mapped[str | None] = mapped_column(String(200))
    credential_number: Mapped[str | None] = mapped_column(String(50))
    issued_on: Mapped[date | None]
    expires_on: Mapped[date | None]
    # The expiry day that was last reminded of.
    reminded_for: Mapped[date | None]

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        CheckConstraint("expires_on >= issued_on", name="expires_after_issue"),
        between("remind_days_before", REMIND_DAYS_RANGE),
    )


class Experience(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A job the employee had elsewhere."""

    __tablename__ = "employee_experiences"
    __audit__ = AuditPolicy("employees.experience")

    employee_id: Mapped[uuid.UUID]
    employer: Mapped[str] = mapped_column(String(200))
    job_title: Mapped[str] = mapped_column(String(200))
    starts_on: Mapped[date]
    ends_on: Mapped[date | None]
    summary: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        CheckConstraint("ends_on >= starts_on", name="ends_after_start"),
        CheckConstraint(f"char_length(summary) <= {SUMMARY_MAX_LENGTH}", name="summary_length"),
    )


class Skill(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """The organization's own list of specializations and skills (Rule §4)."""

    __tablename__ = "skills"
    __audit__ = AuditPolicy("employees.skill")

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    kind: Mapped[str] = mapped_column(String(20))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("kind", SkillKind),
        enum_check("status", RecordStatus),
    )


class EmployeeSkill(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """One of the list's skills that an employee has, once each."""

    __tablename__ = "employee_skills"
    __audit__ = AuditPolicy("employees.employee_skill")

    employee_id: Mapped[uuid.UUID]
    skill_id: Mapped[uuid.UUID]
    # Null: not rated.
    level: Mapped[str | None] = mapped_column(String(20))

    skill: Mapped[Skill] = relationship(
        primaryjoin=lambda: Skill.id == foreign(EmployeeSkill.skill_id),
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        same_organization("employee_id", "employees"),
        same_organization("skill_id", "skills"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "employee_id", "skill_id"),
        Index(None, "organization_id", "skill_id"),
        enum_check("level", SkillLevel),
    )
