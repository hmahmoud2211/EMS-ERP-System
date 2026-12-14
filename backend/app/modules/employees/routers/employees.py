"""Employee records, maintained by HR: `/api/v1/employees` (D-036)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.employees.repositories.specs import EMPLOYEE_SPEC
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreate,
    CanDelete,
    CanUpdate,
    CanView,
)
from app.modules.employees.schemas.employees import (
    EmployeeCreate,
    EmployeeListItem,
    EmployeeRead,
    EmployeeUpdate,
)
from app.modules.employees.services.employees import EmployeeService
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/employees", tags=TAGS)
list_query = ListQueryDependency(EMPLOYEE_SPEC)


@router.get("", name="employees_list_employees", openapi_extra=list_query.openapi_extra)
async def list_employees(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[EmployeeListItem]:
    """Every employee of the active organization, including suspended ones and leavers."""
    page = await EmployeeService(session, access).page(query)
    return ListResponse[EmployeeListItem].from_page(page, EmployeeListItem)


@router.get("/{employee_id}", name="employees_get_employee")
async def get_employee(employee_id: uuid.UUID, session: DbSession, access: CanView) -> EmployeeRead:
    return EmployeeRead.model_validate(await EmployeeService(session, access).get(employee_id))


@router.post(
    "",
    name="employees_create_employee",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_employee(
    payload: EmployeeCreate,
    session: DbSession,
    access: CanCreate,
    request: Request,
    response: Response,
) -> EmployeeRead:
    """Employee codes are unique across the deployment (A-010)."""
    employee = await EmployeeService(session, access).create(payload)
    set_location(request, response, "employees_get_employee", employee_id=employee.id)
    return EmployeeRead.model_validate(employee)


@router.patch("/{employee_id}", name="employees_update_employee", responses=CONFLICT_RESPONSES)
async def update_employee(
    employee_id: uuid.UUID, payload: EmployeeUpdate, session: DbSession, access: CanUpdate
) -> EmployeeRead:
    """Placement changes are checked as a whole: send the team and position with the department."""
    employee = await EmployeeService(session, access).update(employee_id, payload)
    return EmployeeRead.model_validate(employee)


@router.delete(
    "/{employee_id}",
    name="employees_delete_employee",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_employee(employee_id: uuid.UUID, session: DbSession, access: CanDelete) -> None:
    """Only a record nothing refers to can be deleted; otherwise end the employment."""
    await EmployeeService(session, access).delete(employee_id)
