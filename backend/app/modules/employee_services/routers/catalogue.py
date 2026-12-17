"""The services employees can ask for, and who does them: `/employee-services` (D-111)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.employee_services.models import EmployeeService
from app.modules.employee_services.repositories.specs import SERVICE_SPEC
from app.modules.employee_services.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageCatalogue,
    CanView,
)
from app.modules.employee_services.schemas.catalogue import (
    EmployeeServiceCreate,
    EmployeeServiceRead,
    EmployeeServiceUpdate,
)
from app.modules.employee_services.services.catalogue import CatalogueService
from app.modules.employee_services.services.views import ServiceViews
from app.shared.http import set_location
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/employee-services", tags=TAGS)
list_query = ListQueryDependency(SERVICE_SPEC)
ITEM = "/{employee_service_id}"


async def _read(session: DbSession, service: EmployeeService) -> EmployeeServiceRead:
    [read] = await ServiceViews(session, service.organization_id).services([service])
    return read


@router.get("", name="employee_services_list", openapi_extra=list_query.openapi_extra)
async def list_services(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[EmployeeServiceRead]:
    """Every department's: what they do is no secret, only who asked for it."""
    page = await RecordRepository(session, EmployeeService, access.organization_id).page(query)
    return listed(page, await ServiceViews(session, access.organization_id).services(page.items))


@router.get(ITEM, name="employee_services_get")
async def get_service(
    employee_service_id: uuid.UUID, session: DbSession, access: CanView
) -> EmployeeServiceRead:
    services = RecordRepository(session, EmployeeService, access.organization_id)
    return await _read(session, found(await services.get(employee_service_id)))


@router.post(
    "",
    name="employee_services_create",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_service(
    payload: EmployeeServiceCreate,
    session: DbSession,
    access: CanManageCatalogue,
    request: Request,
    response: Response,
) -> EmployeeServiceRead:
    """`409` if the request type is a service already."""
    service = await CatalogueService(session, access).create(payload)
    set_location(request, response, "employee_services_get", employee_service_id=service.id)
    return await _read(session, service)


@router.patch(ITEM, name="employee_services_update", responses=CONFLICT_RESPONSES)
async def update_service(
    employee_service_id: uuid.UUID,
    payload: EmployeeServiceUpdate,
    session: DbSession,
    access: CanManageCatalogue,
) -> EmployeeServiceRead:
    """For what is approved from now on. `active: false` makes it an ordinary request again, which
    nobody is told to do anything about."""
    service = await CatalogueService(session, access).update(employee_service_id, payload)
    return await _read(session, service)
