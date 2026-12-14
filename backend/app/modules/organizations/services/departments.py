"""The department tree.

Each department stores its materialized path, `/<root id>/…/<own id>/`, for subtree queries
(PERMISSIONS §3, the `department` scope). Moving a department rewrites the path of its whole
subtree in the same transaction. A sub-department of a branch-limited department must be in the
same branch.
"""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import Branch, Department
from app.modules.organizations.repositories.structure import (
    department_has_active_dependents,
    department_has_child_outside_branch,
    move_department_subtree,
)
from app.modules.organizations.schemas.departments import DepartmentCreate, DepartmentUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.versioning import ensure_version


def _path(parent: Department | None, department_id: uuid.UUID) -> str:
    return f"{parent.path if parent else '/'}{department_id}/"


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
    }

    async def create(self, payload: DepartmentCreate) -> Department:
        values = payload.model_dump()
        parent = await self._require_active("parent_id", Department, values["parent_id"])
        await self._require_active("branch_id", Branch, values["branch_id"])
        _ensure_same_branch(parent, values["branch_id"])
        department_id = uuid.uuid7()
        return await self._insert(
            values | {"id": department_id, "path": _path(parent, department_id)}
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
        if not moving:
            return await self._update(department, payload.version, changes)
        if parent is not None and parent.path.startswith(department.path):
            raise organizations_error(OrganizationsError.HIERARCHY_CYCLE)
        old_path, new_path = department.path, _path(parent, department.id)

        async def move_subtree() -> None:
            await move_department_subtree(self.session, self.scope, old_path, new_path)

        changes["path"] = new_path
        return await self._update(department, payload.version, changes, also=move_subtree)

    async def activation_blocker(self, record: Department) -> AppError | None:
        return self._parent_blocker(record.parent, record.branch)

    async def deactivation_blocker(self, record: Department) -> AppError | None:
        if await department_has_active_dependents(self.session, self.scope, record.id):
            return organizations_error(OrganizationsError.ACTIVE_DEPENDENTS)
        return None
