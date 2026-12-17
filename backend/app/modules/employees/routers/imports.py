"""Importing employees from a file: `/api/v1/employee-imports` (Q-013, D-112)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanCreate, Storage
from app.modules.employees.schemas.imports import (
    EmployeeImportCheck,
    EmployeeImportRead,
    EmployeeImportRequest,
)
from app.modules.employees.services.imports.service import EmployeeImportService

router = APIRouter(prefix="/employee-imports", tags=TAGS)


def _service(session: DbSession, access: CanCreate, storage: Storage) -> EmployeeImportService:
    return EmployeeImportService(session, access, storage)


Service = Annotated[EmployeeImportService, Depends(_service)]


@router.post("/actions/check", name="employees_check_import", responses=CONFLICT_RESPONSES)
async def check_import(payload: EmployeeImportRequest, service: Service) -> EmployeeImportCheck:
    """What is wrong with the file, row by row. Nothing is written. Also needs
    `employees.contracts.manage` when the file has contracts."""
    return EmployeeImportCheck.model_validate(await service.check(payload.file_id))


@router.post(
    "",
    name="employees_import_employees",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def import_employees(payload: EmployeeImportRequest, service: Service) -> EmployeeImportRead:
    """Adds everyone in the file, or nobody: `409 employees.import_has_problems` when the check
    would find anything. The file is deleted after it."""
    return EmployeeImportRead.model_validate(await service.run(payload.file_id))
