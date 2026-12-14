"""Job positions. A position belongs to one department, or to the whole organization."""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.models import Department, JobPosition
from app.modules.organizations.schemas.positions import JobPositionCreate, JobPositionUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.versioning import ensure_version


class JobPositionService(StructureService[JobPosition]):
    model = JobPosition
    usage_target = usage.JOB_POSITION
    names = ("title_en", "title_ar")
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_job_positions_organization_id_code": "code",
        "fk_job_positions_organization_id_department_id_departments": "department_id",
    }

    async def create(self, payload: JobPositionCreate) -> JobPosition:
        values = payload.model_dump()
        await self._require_active("department_id", Department, values["department_id"])
        return await self._insert(values)

    async def update(self, position_id: uuid.UUID, payload: JobPositionUpdate) -> JobPosition:
        position = await self.get(position_id)
        ensure_version(position.version, payload.version)
        changes = payload.changes()
        if changes.get("department_id", position.department_id) != position.department_id:
            await self._require_active("department_id", Department, changes["department_id"])
        return await self._update(position, payload.version, changes)

    async def activation_blocker(self, record: JobPosition) -> AppError | None:
        return self._parent_blocker(record.department)
