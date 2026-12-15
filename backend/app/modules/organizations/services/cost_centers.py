"""Cost centers: a tree (`app.shared.services.tree`) that costs are counted by, for the group's
own reports. Departments name their usual one; documents may name another."""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import CostCenter, Department
from app.modules.organizations.repositories.structure import any_active
from app.modules.organizations.schemas.cost_centers import CostCenterCreate, CostCenterUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.tree import is_within, move_subtree, path_under
from app.shared.services.versioning import ensure_version


class CostCenterService(StructureService[CostCenter]):
    model = CostCenter
    usage_target = usage.COST_CENTER
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_cost_centers_organization_id_code": "code",
        "fk_cost_centers_organization_id_parent_id_cost_centers": "parent_id",
    }

    async def create(self, payload: CostCenterCreate) -> CostCenter:
        parent = await self._require_active("parent_id", CostCenter, payload.parent_id)
        cost_center_id = uuid.uuid7()
        values = {"id": cost_center_id, "path": path_under(parent, cost_center_id)}
        return await self._insert(payload.model_dump() | values)

    async def update(self, cost_center_id: uuid.UUID, payload: CostCenterUpdate) -> CostCenter:
        cost_center = await self.get(cost_center_id)
        ensure_version(cost_center.version, payload.version)
        changes = payload.changes()
        if changes.get("parent_id", cost_center.parent_id) == cost_center.parent_id:
            return await self._update(cost_center, payload.version, changes)
        parent = await self._require_active("parent_id", CostCenter, changes["parent_id"])
        if parent is not None and is_within(parent, cost_center):
            raise organizations_error(OrganizationsError.HIERARCHY_CYCLE)
        old_path, new_path = cost_center.path, path_under(parent, cost_center.id)

        async def move() -> None:
            organization_id = cost_center.organization_id
            await move_subtree(self.session, CostCenter, organization_id, old_path, new_path)

        changes["path"] = new_path
        return await self._update(cost_center, payload.version, changes, also=move)

    async def activation_blocker(self, record: CostCenter) -> AppError | None:
        return self._parent_blocker(record.parent)

    async def deactivation_blocker(self, record: CostCenter) -> AppError | None:
        """Active cost centers under it, and active departments whose costs go to it."""
        children = CostCenter.parent_id == record.id
        departments = Department.cost_center_id == record.id
        if await any_active(self.session, self.scope, CostCenter, children) or await any_active(
            self.session, self.scope, Department, departments
        ):
            return organizations_error(OrganizationsError.ACTIVE_DEPENDENTS)
        return None
