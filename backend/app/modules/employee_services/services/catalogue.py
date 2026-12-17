"""The services employees can ask for, and who does them (D-111)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext, Caller
from app.modules.approvals.interface import GENERIC_REQUEST, available_types, generic_types
from app.modules.employee_services.models import EmployeeService
from app.modules.employee_services.schemas.catalogue import (
    EmployeeServiceCreate,
    EmployeeServiceUpdate,
)
from app.modules.organizations.interface import Department, find
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import guarded_write
from app.shared.services.records import ReferenceCheck, apply, found, organization_wide_scope
from app.shared.services.versioning import ensure_version

_ONE_PER_TYPE = {
    "uq_employee_services_organization_id_request_type_id": "request_type_id",
}


async def offered_services(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> list[EmployeeService]:
    """Those the caller can ask for now, in the order of the request catalogue."""
    types = await available_types(session, registry, caller, GENERIC_REQUEST)
    services = RecordRepository(session, EmployeeService, caller.organization_id)
    active = await services.all(
        EmployeeService.active, EmployeeService.request_type_id.in_([each.id for each in types])
    )
    by_type = {service.request_type_id: service for service in active}
    return [by_type[each.id] for each in types if each.id in by_type]


class CatalogueService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.scope = organization_wide_scope(access)
        self.organization_id = access.organization_id
        self.services = RecordRepository(session, EmployeeService, access.organization_id)

    async def create(self, payload: EmployeeServiceCreate) -> EmployeeService:
        await self._check_type(payload.request_type_id)
        await self._check_department(payload.department_id)
        service = EmployeeService(
            id=uuid.uuid7(), organization_id=self.organization_id, **payload.model_dump()
        )
        async with guarded_write(self.session, _ONE_PER_TYPE):
            self.session.add(service)
        return await self._committed(service)

    async def update(
        self, service_id: uuid.UUID, payload: EmployeeServiceUpdate
    ) -> EmployeeService:
        """What was asked for already stays with the department that had it."""
        service = found(await self.services.get(service_id, lock=True))
        ensure_version(service.version, payload.version)
        changes = payload.changes()
        if changes.get("department_id", service.department_id) != service.department_id:
            await self._check_department(changes["department_id"])
        apply(service, changes)
        return await self._committed(service)

    async def _check_type(self, request_type_id: uuid.UUID) -> None:
        """Only what is asked for with a form: a leave, for one, is done once it is approved."""
        if not await generic_types(self.session, self.organization_id, [request_type_id]):
            detail = field_detail("request_type_id", FieldErrorCode.INVALID_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _check_department(self, department_id: uuid.UUID) -> None:
        references = ReferenceCheck()
        references.check(
            "department_id", await find(self.session, self.scope, Department, department_id)
        )
        references.raise_if_any()

    async def _committed(self, service: EmployeeService) -> EmployeeService:
        await self.session.commit()
        await self.session.refresh(service)
        return service
