"""The request types somebody can raise another module's records as (D-090, D-104)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Caller
from app.modules.approvals.permissions import MODULE_ID
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.services.audience import path_of
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import ConfigurationSource


@dataclass(frozen=True)
class AvailableType:
    id: uuid.UUID
    workflow_definition_id: uuid.UUID


async def available_types(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller, entity_type: str
) -> list[AvailableType]:
    """The active request types of the entity type that are for the caller and have a published
    workflow, in display order."""
    department_path = await path_of(session, registry, caller)
    available = await RequestRepository(session, caller.organization_id).available(department_path)
    return [
        AvailableType(request_type.id, request_type.workflow_definition_id)
        for request_type, _ in available
        if request_type.entity_type == entity_type
    ]


async def chosen_type(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    entity_type: str,
    request_type_id: uuid.UUID | None,
) -> AvailableType | None:
    """The one the caller named, or the only one there is for them. None while there is none, or
    the organization has the approvals module off: nobody could decide, and the module answers with
    an error of its own."""
    available = {
        kind.id: kind for kind in await available_types(session, registry, caller, entity_type)
    }
    source = ConfigurationSource(registry.feature_flags, registry.configuration_reader)
    current = await source.for_organization(session, caller.organization_id)
    if not available or not current.module_enabled(MODULE_ID):
        return None
    if request_type_id is None and len(available) == 1:
        return next(iter(available.values()))
    if request_type_id not in available:
        missing = request_type_id is None
        code = FieldErrorCode.REQUIRED if missing else FieldErrorCode.INVALID_REFERENCE
        detail = field_detail("request_type_id", code)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    return available[request_type_id]
