"""The organization's own list of specializations and skills (Rule §4, D-101)."""

from collections.abc import Mapping
from typing import ClassVar

from app.modules.employees.models import Skill
from app.shared.services.catalogs import CatalogService


class SkillService(CatalogService[Skill]):
    model = Skill
    constraints: ClassVar[Mapping[str, str]] = {"uq_skills_organization_id_code": "code"}
