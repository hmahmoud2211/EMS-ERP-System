"""The kinds of leave an organization has (D-107)."""

from collections.abc import Mapping
from typing import Any, ClassVar, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.leave.models import LeaveType
from app.modules.leave.services.setup import lock_setup
from app.shared.services.catalogs import CatalogService
from app.shared.services.records import ReferenceCheck, found

_ALSO: Final = "also_deducts_from_id"


class LeaveTypeService(CatalogService[LeaveType]):
    """How a type counts is said once, as it is created: the ledger would be wrong otherwise."""

    model = LeaveType
    constraints: ClassVar[Mapping[str, str]] = {"uq_leave_types_organization_id_code": "code"}

    async def _write(self, record: LeaveType, changes: Mapping[str, Any]) -> None:
        await lock_setup(self.session, record.organization_id)
        if changes.get(_ALSO) is not None:
            await self._check_deducted(changes)
        await super()._write(record, changes)

    async def _check_deducted(self, changes: Mapping[str, Any]) -> None:
        """One with a balance of its own, and that stands alone: nothing is passed on twice."""
        references = ReferenceCheck()
        other = references.check(_ALSO, await self.records.get(changes[_ALSO]))
        references.raise_if_any()
        other = found(other)
        if not other.has_balance or other.also_deducts_from_id is not None:
            detail = field_detail(_ALSO, FieldErrorCode.INVALID_CHOICE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
