"""Employment status actions: `POST /api/v1/employees/{employee_id}/actions/<action>`."""

import uuid

from fastapi import APIRouter

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate
from app.modules.employees.schemas.employees import EmployeeRead, EndEmploymentRequest
from app.modules.employees.services.employment import EmploymentService
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix="/employees/{employee_id}/actions", tags=TAGS)


@router.post("/suspend", name="employees_suspend_employee", responses=CONFLICT_RESPONSES)
async def suspend_employee(
    employee_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanUpdate
) -> EmployeeRead:
    """Active -> suspended. The person stays employed and keeps their placement."""
    service = EmploymentService(session, access)
    return EmployeeRead.model_validate(await service.suspend(employee_id, payload.version))


@router.post("/reinstate", name="employees_reinstate_employee", responses=CONFLICT_RESPONSES)
async def reinstate_employee(
    employee_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanUpdate
) -> EmployeeRead:
    """Suspended or left -> active. The whole placement, and the manager, must be active."""
    service = EmploymentService(session, access)
    return EmployeeRead.model_validate(await service.reinstate(employee_id, payload.version))


@router.post("/end-employment", name="employees_end_employment", responses=CONFLICT_RESPONSES)
async def end_employment(
    employee_id: uuid.UUID, payload: EndEmploymentRequest, session: DbSession, access: CanUpdate
) -> EmployeeRead:
    """Active or suspended -> left. Direct reports must have another manager first."""
    service = EmploymentService(session, access)
    employee = await service.end_employment(employee_id, payload.version, payload.left_on)
    return EmployeeRead.model_validate(employee)
