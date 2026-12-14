"""The department tree of the active organization: `/api/v1/departments`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import DEPARTMENT_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageDepartments,
    CanView,
)
from app.modules.organizations.schemas.departments import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
)
from app.modules.organizations.services.departments import DepartmentService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/departments", tags=TAGS)
list_query = ListQueryDependency(DEPARTMENT_SPEC)


@router.get("", name="organizations_list_departments", openapi_extra=list_query.openapi_extra)
async def list_departments(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[DepartmentRead]:
    """Filter on `parent_id__isnull=true` for the top level, or `parent_id=<id>` for children."""
    page = await DepartmentService(session, access).page(query)
    return ListResponse[DepartmentRead].from_page(page, DepartmentRead)


@router.get("/{department_id}", name="organizations_get_department")
async def get_department(
    department_id: uuid.UUID, session: DbSession, access: CanView
) -> DepartmentRead:
    department = await DepartmentService(session, access).get(department_id)
    return DepartmentRead.model_validate(department)


@router.post(
    "",
    name="organizations_create_department",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_department(
    payload: DepartmentCreate,
    session: DbSession,
    access: CanManageDepartments,
    request: Request,
    response: Response,
) -> DepartmentRead:
    department = await DepartmentService(session, access).create(payload)
    set_location(request, response, "organizations_get_department", department_id=department.id)
    return DepartmentRead.model_validate(department)


@router.patch(
    "/{department_id}", name="organizations_update_department", responses=CONFLICT_RESPONSES
)
async def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    session: DbSession,
    access: CanManageDepartments,
) -> DepartmentRead:
    """Changing `parent_id` moves the department together with its whole subtree."""
    department = await DepartmentService(session, access).update(department_id, payload)
    return DepartmentRead.model_validate(department)


@router.post(
    "/{department_id}/actions/activate",
    name="organizations_activate_department",
    responses=CONFLICT_RESPONSES,
)
async def activate_department(
    department_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageDepartments,
) -> DepartmentRead:
    """The parent department and the branch must be active."""
    service = DepartmentService(session, access)
    department = await service.activate(department_id, payload.version)
    return DepartmentRead.model_validate(department)


@router.post(
    "/{department_id}/actions/deactivate",
    name="organizations_deactivate_department",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_department(
    department_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageDepartments,
    usage: ActiveUsage,
) -> DepartmentRead:
    """Active sub-departments, teams, and positions must be deactivated or moved first."""
    service = DepartmentService(session, access)
    department = await service.deactivate(department_id, payload.version, usage)
    return DepartmentRead.model_validate(department)


@router.delete(
    "/{department_id}",
    name="organizations_delete_department",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_department(
    department_id: uuid.UUID, session: DbSession, access: CanManageDepartments
) -> None:
    """Only a department that nothing refers to can be deleted; otherwise deactivate it."""
    await DepartmentService(session, access).delete(department_id)
