"""Branches: the business locations of an organization. At most one is the headquarters."""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import Branch, Department
from app.modules.organizations.repositories import organizations as organizations_repository
from app.modules.organizations.repositories.structure import any_active
from app.modules.organizations.schemas.branches import BranchCreate, BranchUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.records import found


class BranchService(StructureService[Branch]):
    model = Branch
    usage_target = usage.BRANCH
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_branches_organization_id_code": "code",
        "uq_branches_headquarters": "is_headquarters",
        "fk_branches_country_code_countries": "country_code",
    }

    async def create(self, payload: BranchCreate) -> Branch:
        values = payload.model_dump()
        if values["country_code"] is None:
            organization = found(
                await organizations_repository.get(
                    self.session, self.scope, self.scope.organization_id
                )
            )
            values["country_code"] = organization.country_code
        return await self._insert(values)

    async def update(self, branch_id: uuid.UUID, payload: BranchUpdate) -> Branch:
        branch = await self.get(branch_id)
        return await self._update(branch, payload.version, payload.changes())

    async def deactivation_blocker(self, record: Branch) -> AppError | None:
        """Active departments limited to the branch must be moved or deactivated first."""
        in_use = await any_active(
            self.session, self.scope, Department, Department.branch_id == record.id
        )
        return organizations_error(OrganizationsError.ACTIVE_DEPENDENTS) if in_use else None
