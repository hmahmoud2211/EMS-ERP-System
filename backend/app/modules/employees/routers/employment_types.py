"""The organization's employment types: `/api/v1/employment-types` (D-100). Whoever may see
contracts may read the list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.employees.repositories.specs import EMPLOYMENT_TYPE_SPEC
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageEmploymentTypes,
    CanViewContracts,
)
from app.modules.employees.schemas.employment_types import (
    EmploymentTypeCreate,
    EmploymentTypeRead,
    EmploymentTypeUpdate,
)
from app.modules.employees.services.employment_types import EmploymentTypeService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/employment-types", tags=TAGS)
list_query = ListQueryDependency(EMPLOYMENT_TYPE_SPEC)
ITEM = "/{employment_type_id}"


@router.get("", name="employees_list_employment_types", openapi_extra=list_query.openapi_extra)
async def list_employment_types(
    session: DbSession, access: CanViewContracts, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[EmploymentTypeRead]:
    page = await EmploymentTypeService(session, access).page(query)
    return ListResponse[EmploymentTypeRead].from_page(page, EmploymentTypeRead)


@router.get(ITEM, name="employees_get_employment_type")
async def get_employment_type(
    employment_type_id: uuid.UUID, session: DbSession, access: CanViewContracts
) -> EmploymentTypeRead:
    record = await EmploymentTypeService(session, access).get(employment_type_id)
    return EmploymentTypeRead.model_validate(record)


@router.post(
    "",
    name="employees_create_employment_type",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_employment_type(
    payload: EmploymentTypeCreate,
    session: DbSession,
    access: CanManageEmploymentTypes,
    request: Request,
    response: Response,
) -> EmploymentTypeRead:
    record = await EmploymentTypeService(session, access).create(payload)
    set_location(request, response, "employees_get_employment_type", employment_type_id=record.id)
    return EmploymentTypeRead.model_validate(record)


@router.patch(ITEM, name="employees_update_employment_type", responses=CONFLICT_RESPONSES)
async def update_employment_type(
    employment_type_id: uuid.UUID,
    payload: EmploymentTypeUpdate,
    session: DbSession,
    access: CanManageEmploymentTypes,
) -> EmploymentTypeRead:
    record = await EmploymentTypeService(session, access).update(employment_type_id, payload)
    return EmploymentTypeRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/activate",
    name="employees_activate_employment_type",
    responses=CONFLICT_RESPONSES,
)
async def activate_employment_type(
    employment_type_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageEmploymentTypes,
) -> EmploymentTypeRead:
    service = EmploymentTypeService(session, access)
    record = await service.activate(employment_type_id, payload.version)
    return EmploymentTypeRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="employees_deactivate_employment_type",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_employment_type(
    employment_type_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageEmploymentTypes,
) -> EmploymentTypeRead:
    """New contracts can't choose it any more. Contracts that have it keep it."""
    service = EmploymentTypeService(session, access)
    record = await service.deactivate(employment_type_id, payload.version)
    return EmploymentTypeRead.model_validate(record)


@router.delete(
    ITEM,
    name="employees_delete_employment_type",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_employment_type(
    employment_type_id: uuid.UUID, session: DbSession, access: CanManageEmploymentTypes
) -> None:
    """Only one that no contract has; otherwise deactivate it."""
    await EmploymentTypeService(session, access).delete(employment_type_id)
