"""An employee's qualifications, certificates, earlier jobs, and skills (D-101)."""

from collections.abc import Mapping
from typing import Any, ClassVar

from sqlalchemy.orm import selectinload

from app.modules.employees.models import (
    Certification,
    EmployeeSkill,
    Experience,
    Qualification,
    Skill,
)
from app.modules.employees.services.parts import PartService
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck


class QualificationService(PartService[Qualification]):
    """The latest first; one without a year may not be finished yet."""

    model = Qualification
    limit = 20
    order_by = (Qualification.completed_year.desc().nulls_first(),)


class CertificationService(PartService[Certification]):
    """The next to expire first."""

    model = Certification
    limit = 50
    order_by = (Certification.expires_on.asc().nulls_last(),)
    days = ("issued_on", "expires_on")


class ExperienceService(PartService[Experience]):
    """The latest first."""

    model = Experience
    limit = 30
    order_by = (Experience.starts_on.desc(),)
    days = ("starts_on", "ends_on")


class EmployeeSkillService(PartService[EmployeeSkill]):
    model = EmployeeSkill
    limit = 50
    options = (selectinload(EmployeeSkill.skill),)
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_employee_skills_organization_id_employee_id_skill_id": "skill_id"
    }

    async def _write(self, part: Any, changes: dict[str, Any]) -> None:
        """A newly chosen skill is an active one of the organization's list."""
        if "skill_id" in changes:
            skills = RecordRepository(self.session, Skill, self.scope.organization_id)
            checks = ReferenceCheck()
            checks.check("skill_id", await skills.get(changes["skill_id"]))
            checks.raise_if_any()
        await super()._write(part, changes)
