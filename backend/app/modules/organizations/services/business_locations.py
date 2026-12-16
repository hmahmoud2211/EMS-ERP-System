"""Business locations: where people work, for attendance (D-103)."""

import uuid
from collections.abc import Mapping
from typing import Any, ClassVar, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.organizations import usage
from app.modules.organizations.models import Branch, BusinessLocation
from app.modules.organizations.schemas.business_locations import (
    BusinessLocationCreate,
    BusinessLocationUpdate,
)
from app.modules.organizations.services.structure import StructureService
from app.shared.services.records import merged
from app.shared.services.versioning import ensure_version

_POSITION: Final = ("latitude", "longitude", "radius_meters")


class BusinessLocationService(StructureService[BusinessLocation]):
    model = BusinessLocation
    usage_target = usage.BUSINESS_LOCATION
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_business_locations_organization_id_code": "code",
        "fk_business_locations_organization_id_branch_id_branches": "branch_id",
    }

    async def create(self, payload: BusinessLocationCreate) -> BusinessLocation:
        values = payload.model_dump()
        _check_position(values)
        await self._require_active("branch_id", Branch, values["branch_id"])
        return await self._insert(values)

    async def update(
        self, location_id: uuid.UUID, payload: BusinessLocationUpdate
    ) -> BusinessLocation:
        location = await self.get(location_id)
        ensure_version(location.version, payload.version)
        changes = payload.changes()
        _check_position(merged(location, changes, *_POSITION))
        if changes.get("branch_id", location.branch_id) != location.branch_id:
            await self._require_active("branch_id", Branch, changes["branch_id"])
        return await self._update(location, payload.version, changes)

    async def activation_blocker(self, record: BusinessLocation) -> AppError | None:
        return self._parent_blocker(record.branch)


def _check_position(values: Mapping[str, Any]) -> None:
    """The coordinates and the radius are all there, or none is."""
    missing = [name for name in _POSITION if values[name] is None]
    if 0 < len(missing) < len(_POSITION):
        details = [field_detail(name, FieldErrorCode.REQUIRED) for name in missing]
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
