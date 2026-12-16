"""Employment types: the organization's own list that contracts choose from (Rule §4, D-100)."""

from collections.abc import Mapping
from typing import ClassVar

from app.modules.employees.models import EmploymentType
from app.shared.services.catalogs import CatalogService


class EmploymentTypeService(CatalogService[EmploymentType]):
    model = EmploymentType
    constraints: ClassVar[Mapping[str, str]] = {"uq_employment_types_organization_id_code": "code"}
