"""The department tree (`app.shared.services.tree`), which the `department` scope follows
(PERMISSIONS §3).

A sub-department of a branch-limited department must be in the same branch. A department's cost
center is the one its costs go to unless a document names another.
"""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import Branch, CostCenter, Department
from app.modules.organizations.repositories.structure import (
    department_has_active_dependents,
    department_has_child_outside_branch,
)
from app.modules.organizations.schemas.departments import DepartmentCreate, DepartmentUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.tree import is_within, move_subtree, path_under
from app.shared.services.versioning import ensure_version


def _ensure_same_branch(parent: Department | None, branch_id: uuid.UUID | None) -> None:
    if parent is not None and parent.branch_id is not None and branch_id != parent.branch_id:
        raise organizations_error(OrganizationsError.DEPARTMENT_BRANCH_MISMATCH)


class DepartmentService(StructureService[Department]):
    model = Department
    usage_target = usage.DEPARTMENT
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_departments_organization_id_code": "code",
        "fk_departments_organization_id_branch_id_branches": "branch_id",
        "fk_departments_organization_id_parent_id_departments": "parent_id",
        "fk_departments_organization_id_cost_center_id_cost_centers": "cost_center_id",
    }

    async def create(self, payload: DepartmentCreate) -> Department:
        values = payload.model_dump()
        parent = await self._require_active("parent_id", Department, values["parent_id"])
        await self._require_active("branch_id", Branch, values["branch_id"])
        await self._require_active("cost_center_id", CostCenter, values["cost_center_id"])
        _ensure_same_branch(parent, values["branch_id"])
        department_id = uuid.uuid7()
        return await self._insert(
            values | {"id": department_id, "path": path_under(parent, department_id)}
        )

    async def update(self, department_id: uuid.UUID, payload: DepartmentUpdate) -> Department:
        department = await self.get(department_id)
        ensure_version(department.version, payload.version)
        changes = payload.changes()
        moving = changes.get("parent_id", department.parent_id) != department.parent_id
        branch_id = changes.get("branch_id", department.branch_id)
        if moving:
            parent = await self._require_active("parent_id", Department, changes["parent_id"])
        else:
            parent = department.parent
        if branch_id != department.branch_id:
            await self._require_active("branch_id", Branch, branch_id)
            if branch_id is not None and await department_has_child_outside_branch(
                self.session, self.scope, department.id, branch_id
            ):
                raise organizations_error(OrganizationsError.DEPARTMENT_BRANCH_MISMATCH)
        _ensure_same_branch(parent, branch_id)
        if changes.get("cost_center_id", department.cost_center_id) != department.cost_center_id:
            await self._require_active("cost_center_id", CostCenter, changes["cost_center_id"])
        if not moving:
            return await self._update(department, payload.version, changes)
        if parent is not None and is_within(parent, department):
            raise organizations_error(OrganizationsError.HIERARCHY_CYCLE)
        old_path, new_path = department.path, path_under(parent, department.id)

        async def move() -> None:
            organization_id = department.organization_id
            await move_subtree(self.session, Department, organization_id, old_path, new_path)

        changes["path"] = new_path
        return await self._update(department, payload.version, changes, also=move)

    async def activation_blocker(self, record: Department) -> AppError | None:
        return self._parent_blocker(record.parent, record.branch)

    async def deactivation_blocker(self, record: Department) -> AppError | None:
        if await department_has_active_dependents(self.session, self.scope, record.id):
            return organizations_error(OrganizationsError.ACTIVE_DEPENDENTS)
        return None
