"""The employee directory, readable by every internal user: `/api/v1/employee-directory`.

Basic fields of active employees only (PERMISSIONS §4.1). The full record is `/employees`.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.employees.repositories.specs import DIRECTORY_SPEC
from app.modules.employees.routers.common import TAGS, CanViewDirectory
from app.modules.employees.schemas.directory import DirectoryEntry, ReportingLine
from app.modules.employees.services.directory import DirectoryService
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/employee-directory", tags=TAGS)
list_query = ListQueryDependency(DIRECTORY_SPEC)


@router.get("", name="employees_list_directory_entries", openapi_extra=list_query.openapi_extra)
async def list_directory_entries(
    session: DbSession,
    access: CanViewDirectory,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[DirectoryEntry]:
    page = await DirectoryService(session, access).page(query)
    return ListResponse[DirectoryEntry].from_page(page, DirectoryEntry)


@router.get("/{employee_id}", name="employees_get_directory_entry")
async def get_directory_entry(
    employee_id: uuid.UUID, session: DbSession, access: CanViewDirectory
) -> DirectoryEntry:
    return DirectoryEntry.model_validate(await DirectoryService(session, access).get(employee_id))


@router.get("/{employee_id}/reporting-line", name="employees_get_reporting_line")
async def get_reporting_line(
    employee_id: uuid.UUID, session: DbSession, access: CanViewDirectory
) -> ReportingLine:
    """The managers above the employee, nearest first, and their active direct reports."""
    line = await DirectoryService(session, access).reporting_line(employee_id)
    return ReportingLine(
        employee=DirectoryEntry.model_validate(line.employee),
        managers=[DirectoryEntry.model_validate(manager) for manager in line.managers],
        direct_reports=[DirectoryEntry.model_validate(report) for report in line.direct_reports],
    )
